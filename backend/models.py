"""
数据模型定义 — 定义数据库中所有的表和字段结构
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
类比 Android Room 开发：
  SQLAlchemy Model  = Room 的 @Entity 注解的数据类
  Column(...)       = Room 的 @ColumnInfo 字段属性
  relationship(...) = Room 的 @Relation 外键关系
  Base              = RoomDatabase 的基类
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
from datetime import datetime, timezone, timedelta
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import relationship
from database import Base
import enum


# ──────────────────────────────────────────────
# 中国时区（东八区）— 用于计算「今天」的日期
# ──────────────────────────────────────────────
# 为什么要显式指定时区？
#   服务器可能部署在 UTC 时区，如果不指定，凌晨 0~8 点之间的
#   「今天」会算错一天。这里固定用东八区，保证日期对用户正确。
CST = timezone(timedelta(hours=8))


def today_str() -> str:
    """返回中国时区的「今天」日期，格式 YYYY-MM-DD（如 2026-12-25）"""
    return datetime.now(CST).date().isoformat()


# ──────────────────────────────────────────────
# 枚举类型（固定选项的字段，类似 Kotlin 的 enum class）
# ──────────────────────────────────────────────
class CategoryType(str, enum.Enum):
    """三大分类类型 — 用于主题分组"""
    WORK = "work"       # 工作
    STUDY = "study"     # 学习
    OBSERVE = "observe" # 观察


class TaskStatus(str, enum.Enum):
    """任务的三态流转 — Todo → Doing → Done"""
    TODO = "todo"       # 计划中，还没开始
    DOING = "doing"     # 正在进行中（可以有多个）
    DONE = "done"       # 已完成


class ImportanceLevel(int, enum.Enum):
    """任务重要程度 — 1 到 5 星"""
    ONE = 1
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5


class DailyZone(str, enum.Enum):
    """每日待办的分区 — 个人区 / 工作区"""
    PERSONAL = "personal"  # 个人区
    WORK = "work"          # 工作区


# ──────────────────────────────────────────────
# 用户表 — 每个用户可以独立注册账号
# ──────────────────────────────────────────────
class User(Base):
    """
    用户表：存储每个注册用户的基本信息。

    密码存储使用 PBKDF2 哈希 + 随机盐 (见 auth.py)，
    数据库中绝不存储明文密码。
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False, unique=True, index=True)  # 唯一用户名，建立索引加速查询
    password_hash = Column(String(200), nullable=False)  # 哈希后的密码，不是明文
    created_at = Column(DateTime, default=datetime.utcnow)

    # 一对多关系：一个用户有多个主题，删除用户时级联删除其所有主题
    topics = relationship("Topic", back_populates="user", cascade="all, delete-orphan")
    # 一对多关系：一个用户有多个每日待办
    daily_todos = relationship("DailyTodo", back_populates="user", cascade="all, delete-orphan")

    def to_dict(self):
        """转为 API 可返回的字典格式"""
        return {
            "id": self.id,
            "username": self.username,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


# ──────────────────────────────────────────────
# 父主题（分类）表 — 系统预置三类 + 用户自定义父主题
# ──────────────────────────────────────────────
class Category(Base):
    """
    父主题表：工作 / 学习 / 观察 是系统预置，所有用户共享；
    用户也可以创建自己的父主题（如「财务」「运动」），仅自己可见。

    user_id 为 NULL  → 系统预置的全局父主题（seed_data 创建）
    user_id 非 NULL  → 某个用户自定义的父主题（只有该用户能看到）

    注意：name 和 type 不再有全局唯一约束，
    因为不同用户可以各自创建同名父主题（如 A 和 B 都有「财务」）。
    重名校验改在接口层按「全局 + 当前用户」范围做。
    """
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    type = Column(String(30), nullable=False)  # work / study / observe / custom
    icon = Column(String(10), default="📋")
    sort_order = Column(Integer, default=0)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)  # NULL = 系统预置
    created_at = Column(DateTime, default=datetime.utcnow)

    topics = relationship("Topic", back_populates="category", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "icon": self.icon,
            "sortOrder": self.sort_order,
            "isCustom": self.user_id is not None,  # 是否为用户自定义的父主题
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


# ──────────────────────────────────────────────
# 主题表 — 每个用户独立管理自己的主题
# ──────────────────────────────────────────────
class Topic(Base):
    """
    主题表：日常工作、英语学习、育儿观察等。
    
    关键改动：新增 user_id 外键，每个用户只能看到和操作自己的主题。
    这样 A 用户创建的主题，B 用户完全看不到。
    """
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, default="")
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # 新增：归属用户
    is_default = Column(Integer, default=0)  # 1 = 默认主题（每个用户注册时创建的"日常工作"）
    color = Column(String(20), default="#5B7C99")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # SQLAlchemy 的关系映射 — 用法类似 Room 的 @Relation
    category = relationship("Category", back_populates="topics")
    user = relationship("User", back_populates="topics")
    tasks = relationship("Task", back_populates="topic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "categoryId": self.category_id,
            "categoryType": None,  # 由路由层查询 category 关系后填充
            "isDefault": bool(self.is_default),
            "color": self.color,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


# ──────────────────────────────────────────────
# 任务表 — Todo / Doing / Done 三态流转
# ──────────────────────────────────────────────
class Task(Base):
    """
    任务表：Todo / Doing / Done 三态，带重要程度星级。
    
    任务属于具体主题，主题属于具体用户。
    所以查询任务时通过 topic → user_id 就能确保数据隔离。
    """
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)       # 任务标题
    description = Column(Text, default="")             # 详细描述
    status = Column(String(10), nullable=False, default="todo")  # todo / doing / done
    importance = Column(Integer, default=3)            # 重要程度 1-5 星
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    completed_at = Column(DateTime, nullable=True)     # 完成时间（status 变为 done 时自动记录）
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    topic = relationship("Topic", back_populates="tasks")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "importance": self.importance,
            "topicId": self.topic_id,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


# ──────────────────────────────────────────────
# 每日待办表 — 每天的工作区 / 个人区待办事项
# ──────────────────────────────────────────────
class DailyTodo(Base):
    """
    每日待办表：记录某一天的工作区 / 个人区待办事项。

    核心设计（跨天滚动）：
      - 每个待办有一个 todo_date（它属于哪一天）
      - 如果当天没做完，第二天打开页面时会「滚动」：
        自动把之前未完成的待办带到今天，同时保留 start_date
        （开始日期）用来标注「这件事从哪天开始拖到现在」。
      - done 标记完成后沉到底部；done_at 记录完成时间。

    字段说明：
      zone       : personal（个人区）/ work（工作区）
      todo_date  : 这个待办当前属于哪一天（跨天滚动时更新）
      start_date : 待办最早是哪天创建的（用于展示「开始于 xx/xx」）
      done       : 是否已完成
      done_at    : 完成时间（用于日历统计「当天完成情况」）
    """
    __tablename__ = "daily_todos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    zone = Column(String(20), nullable=False, default="personal")  # personal / work
    title = Column(String(500), nullable=False)
    todo_date = Column(String(10), nullable=False, index=True)   # YYYY-MM-DD，当前归属日期
    start_date = Column(String(10), nullable=False)               # YYYY-MM-DD，最早创建日期
    done = Column(Integer, default=0)                             # 0 = 未完成，1 = 已完成
    done_at = Column(DateTime, nullable=True)                     # 完成时间
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 反向关系：一个待办属于一个用户
    user = relationship("User", back_populates="daily_todos")

    def to_dict(self):
        return {
            "id": self.id,
            "zone": self.zone,
            "title": self.title,
            "todoDate": self.todo_date,
            "startDate": self.start_date,
            "done": bool(self.done),
            "doneAt": self.done_at.isoformat() if self.done_at else None,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }
