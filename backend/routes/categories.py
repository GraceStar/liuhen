"""
父主题（分类）路由 — 系统预置三类 + 用户自定义父主题
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
接口列表：
  GET    /api/categories           → 当前可见的父主题（系统预置 + 自己创建的）
  POST   /api/categories           → 新建自定义父主题（需登录）
  PUT    /api/categories/{id}      → 修改自定义父主题名称/图标（需登录）
  DELETE /api/categories/{id}      → 删除自定义父主题（需登录，且下面不能有主题）
  GET    /api/categories/{id}      → 查询单个父主题

数据隔离规则：
  - user_id 为 NULL 的分类 = 系统预置（工作/学习/观察），所有人可见、不可改不可删
  - user_id 为当前用户的分类 = 该用户自定义的父主题，仅自己可见、可改可删
  - 其他用户自定义的分类完全不可见

类比 Android：
  这里的 router 就像 Retrofit 接口定义 + 服务端实现二合一；
  Depends(get_current_user) 相当于一个「登录拦截器」。
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from database import get_db
from models import Category, Topic, User
from schemas import CategoryCreate, CategoryUpdate
from routes.auth import get_current_user
from auth import decode_token

router = APIRouter(prefix="/api/categories", tags=["父主题管理"])


async def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """
    可选登录用户 — 带了有效令牌就返回用户，没带/无效就返回 None。

    为什么需要它？
      GET /api/categories 既要在登录后返回「系统预置 + 我的自定义父主题」，
      也要在未登录时能返回系统预置（不直接报 401）。
    """
    if not authorization:
        return None
    parts = authorization.split(" ")
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    payload = decode_token(parts[1])
    if not payload:
        return None
    result = await db.execute(select(User).where(User.id == payload["user_id"]))
    return result.scalar_one_or_none()


@router.get("")
async def list_categories(
    current_user: Optional[User] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    """
    获取当前用户可见的父主题列表：
      系统预置（工作/学习/观察）+ 自己创建的自定义父主题。
    按 sort_order 排序，保证顺序稳定。
    """
    if current_user:
        # 全局预置 或 自己创建的
        condition = or_(Category.user_id.is_(None), Category.user_id == current_user.id)
    else:
        # 未登录只能看系统预置
        condition = Category.user_id.is_(None)

    result = await db.execute(
        select(Category).where(condition).order_by(Category.sort_order, Category.id)
    )
    return [c.to_dict() for c in result.scalars().all()]


@router.post("")
async def create_category(
    data: CategoryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    新建自定义父主题（与工作/学习/观察并列）。

    - 名称不能与「系统预置 + 自己已有」的父主题重名（不同用户之间可以重名）
    - type 统一记为 "custom"，用于和内置三类区分
    - sort_order 取当前最大值 + 1，排到最后
    """
    name = data.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="父主题名称不能为空")

    # 查重：全局预置 + 自己创建的（别人的自定义分类看不到，也不参与查重）
    result = await db.execute(
        select(Category).where(
            Category.name == name,
            or_(Category.user_id.is_(None), Category.user_id == current_user.id),
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="已存在同名父主题")

    # 新父主题排到最后
    max_order = (await db.execute(select(func.max(Category.sort_order)))).scalar() or 0

    category = Category(
        name=name,
        type="custom",
        icon=data.icon or "📋",
        sort_order=max_order + 1,
        user_id=current_user.id,   # 绑定到当前用户 → 只有自己能看见
    )
    db.add(category)
    await db.flush()
    await db.refresh(category)
    return category.to_dict()


@router.put("/{category_id}")
async def update_category(
    category_id: int,
    data: CategoryUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    修改自定义父主题（名称 / 图标）。
    系统预置的三类不可修改；别人的自定义父主题也不可修改。
    """
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="父主题不存在")
    if category.user_id is None:
        raise HTTPException(status_code=403, detail="系统预置父主题不可修改")
    if category.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="父主题不存在或无权限")

    update_data = data.model_dump(exclude_unset=True)

    # 如果改了名称，先检查是否与自己可见的其他父主题重名
    if "name" in update_data:
        new_name = update_data["name"].strip()
        if not new_name:
            raise HTTPException(status_code=400, detail="父主题名称不能为空")
        duplicate = await db.execute(
            select(Category).where(
                Category.name == new_name,
                Category.id != category_id,
                or_(Category.user_id.is_(None), Category.user_id == current_user.id),
            )
        )
        if duplicate.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="已存在同名父主题")
        update_data["name"] = new_name

    for key, value in update_data.items():
        setattr(category, key, value)

    await db.flush()
    await db.refresh(category)
    return category.to_dict()


@router.delete("/{category_id}")
async def delete_category(
    category_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    删除自定义父主题。

    安全保护：如果这个父主题下面还有主题（子主题），拒绝删除，
    提示用户先把主题删掉或移走 —— 避免误删一整块数据。
    系统预置的三类不可删除。
    """
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="父主题不存在")
    if category.user_id is None:
        raise HTTPException(status_code=403, detail="系统预置父主题不可删除")
    if category.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="父主题不存在或无权限")

    # 统计该父主题下还有多少个子主题
    topic_count = (
        await db.execute(select(func.count(Topic.id)).where(Topic.category_id == category_id))
    ).scalar() or 0
    if topic_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"该父主题下还有 {topic_count} 个主题，请先删除或移走这些主题",
        )

    await db.delete(category)
    await db.flush()
    return {"ok": True, "message": f"父主题「{category.name}」已删除"}


@router.get("/{category_id}")
async def get_category(category_id: int, db: AsyncSession = Depends(get_db)):
    """查询单个父主题（公开信息，用于调试或详情页）"""
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="父主题不存在")
    return category.to_dict()
