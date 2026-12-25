"""数据库连接配置 - 类似 Android Room 的 Database 类"""
import os
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./liuhen.db")

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# ──────────────────────────────────────────────
# SQLite 并发优化（很关键，否则会偶发 500 "database is locked"）
# ──────────────────────────────────────────────
# SQLite 默认是「回滚日志」模式：读和写互斥。
# 前端有轮询请求（每日待办汇总等），如果「读」还没结束、同时又来一个「写」
# （比如新建父主题），写入就会报 database is locked → 接口 500。
#
# 解决办法（每次建立连接时执行 3 条 PRAGMA）：
#   1. journal_mode=WAL   → 读写不再互斥（读可以读到旧快照，写照常进行）
#   2. busy_timeout=5000  → 万一真撞上了，等 5 秒而不是立刻报错
#   3. synchronous=NORMAL → WAL 模式下的推荐值，兼顾安全与速度
if DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()


class Base(DeclarativeBase):
    """所有 Model 的基类 - 类似 Room 的 @Entity 基类"""
    pass


async def get_db():
    """依赖注入：每次请求获取一个数据库会话"""
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db():
    """初始化数据库 - 创建所有表，并对老库做轻量迁移"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await _migrate_categories(conn)


async def _migrate_categories(conn):
    """
    迁移：给 categories 表增加 user_id 列，并去掉 name / type 的 UNIQUE 约束。

    背景：
      最初 categories 只有系统预置的三大类，name 和 type 都是全局唯一的。
      现在允许用户创建自定义父主题（不同用户可以同名），所以要去掉唯一约束。

    为什么是「重建表」？
      SQLite 不支持 ALTER TABLE 直接删除约束，
      标准做法是：建新表 → 拷数据 → 删旧表 → 改名。

    幂等性：检查到 user_id 列已存在就直接跳过，可重复执行。
    注意：新库由 create_all 直接建好（已有 user_id 列），此函数会自动跳过。
    """
    res = await conn.exec_driver_sql("PRAGMA table_info(categories)")
    cols = [row[1] for row in res.fetchall()]
    if not cols or "user_id" in cols:
        return  # 表不存在（极罕见）或已经迁移过

    await conn.exec_driver_sql(
        """
        CREATE TABLE categories_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(50) NOT NULL,
            type VARCHAR(30) NOT NULL,
            icon VARCHAR(10),
            sort_order INTEGER,
            created_at DATETIME,
            user_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users (id)
        )
        """
    )
    await conn.exec_driver_sql(
        """
        INSERT INTO categories_new (id, name, type, icon, sort_order, created_at, user_id)
        SELECT id, name, type, icon, sort_order, created_at, NULL FROM categories
        """
    )
    await conn.exec_driver_sql("DROP TABLE categories")
    await conn.exec_driver_sql("ALTER TABLE categories_new RENAME TO categories")
    await conn.exec_driver_sql(
        "CREATE INDEX IF NOT EXISTS ix_categories_user_id ON categories (user_id)"
    )
