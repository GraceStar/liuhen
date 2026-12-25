"""数据库连接配置 - 类似 Android Room 的 Database 类"""
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./liuhen.db")

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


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
