"""
每日待办路由 — 工作区 / 个人区的每日待办管理
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
接口列表：
  GET    /api/daily-todos?date=YYYY-MM-DD  → 获取某天的待办（默认今天，打开今天时自动滚动遗留项）
  POST   /api/daily-todos                  → 创建待办（默认今天）
  PUT    /api/daily-todos/{id}             → 更新（改标题/分区/完成状态）
  DELETE /api/daily-todos/{id}             → 删除
  GET    /api/daily-todos/summary?date=    → 某天汇总（总览入口 + 日历点选查看）
  GET    /api/daily-todos/calendar?year=&month= → 日历月度统计

核心逻辑 —— 「跨天滚动」：
  用户选了「打开当天时自动把之前没做完的带过来」。
  所以在获取「今天」的待办时，会先把所有 todo_date < 今天 且 未完成
  的待办的 todo_date 更新为今天。这样昨天没做完的事，今天打开就自动出现了。
  start_date 保持不变，用于标注「开始于 xx/xx」（显示这件事拖了几天）。
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from database import get_db
from models import DailyTodo, User, today_str
from schemas import DailyTodoCreate, DailyTodoUpdate, DailyTodoSummary
from routes.auth import get_current_user

router = APIRouter(prefix="/api/daily-todos", tags=["每日待办"])


async def _rollover_pending(db: AsyncSession, user_id: int, target_date: str):
    """
    跨天滚动：把所有 todo_date < target_date 且未完成的待办，滚动到 target_date。

    类比说明：
      每天结束时，你没做完的事「遗留」了下来。第二天打开页面，
      这一步把这些遗留项「搬」到今天，让它们继续出现在你的待办里。
      只有未完成的会滚动，已完成的留在原日期（用于日历回顾）。
    """
    result = await db.execute(
        select(DailyTodo).where(
            DailyTodo.user_id == user_id,
            DailyTodo.todo_date < target_date,
            DailyTodo.done == 0,          # 只滚动未完成的
        )
    )
    pending = result.scalars().all()
    for item in pending:
        item.todo_date = target_date      # 搬到今天
    await db.flush()
    return len(pending)


@router.get("")
async def list_daily_todos(
    date: str = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    获取某天的每日待办（默认今天）。

    如果请求的是今天，先执行跨天滚动，把之前遗留的未完成项带过来。
    历史日期不滚动（只是查看）。
    """
    target = date or today_str()

    # 只有当查看「今天」时才滚动遗留项
    if target == today_str():
        await _rollover_pending(db, current_user.id, target)

    result = await db.execute(
        select(DailyTodo)
        .where(DailyTodo.user_id == current_user.id, DailyTodo.todo_date == target)
        .order_by(DailyTodo.done.asc(), DailyTodo.start_date.asc(), DailyTodo.created_at.asc())
    )
    todos = result.scalars().all()
    return [t.to_dict() for t in todos]


@router.post("")
async def create_daily_todo(
    data: DailyTodoCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    创建一条每日待办。
    默认归属今天；也可通过 date 参数指定某一天（一般用不到，前端默认今天）。
    """
    target = data.date or today_str()
    todo = DailyTodo(
        user_id=current_user.id,
        zone=data.zone,
        title=data.title,
        todo_date=target,
        start_date=target,   # 新建时，开始日期 = 归属日期
        done=0,
    )
    db.add(todo)
    await db.flush()
    await db.refresh(todo)
    return todo.to_dict()


@router.put("/{todo_id}")
async def update_daily_todo(
    todo_id: int,
    data: DailyTodoUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    更新每日待办：改标题 / 改分区 / 标记完成。

    标记完成（done=true）时自动记录 done_at 时间，用于日历统计。
    取消完成（done=false）时清空 done_at。
    """
    result = await db.execute(
        select(DailyTodo).where(
            DailyTodo.id == todo_id, DailyTodo.user_id == current_user.id
        )
    )
    todo = result.scalar_one_or_none()
    if not todo:
        raise HTTPException(status_code=404, detail="待办不存在或无权限")

    update_data = data.model_dump(exclude_unset=True)

    # done 状态单独处理（需要同时更新 done_at）
    if "done" in update_data:
        from datetime import datetime
        is_done = update_data.pop("done")
        todo.done = 1 if is_done else 0
        todo.done_at = datetime.utcnow() if is_done else None

    for key, value in update_data.items():
        setattr(todo, key, value)

    await db.flush()
    await db.refresh(todo)
    return todo.to_dict()


@router.delete("/{todo_id}")
async def delete_daily_todo(
    todo_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """删除一条每日待办（只能删自己的）。"""
    result = await db.execute(
        select(DailyTodo).where(
            DailyTodo.id == todo_id, DailyTodo.user_id == current_user.id
        )
    )
    todo = result.scalar_one_or_none()
    if not todo:
        raise HTTPException(status_code=404, detail="待办不存在或无权限")

    await db.delete(todo)
    await db.flush()
    return {"ok": True, "message": "已删除"}


@router.get("/summary")
async def daily_summary(
    date: str = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    某天的待办汇总 — 用于总览面板入口卡片 + 日历点选查看详情。

    返回该天个人区 / 工作区各自的完成数与未完成数。
    注意：这里不触发跨天滚动（纯只读查询），避免查看历史时改动数据。
    """
    target = date or today_str()
    result = await db.execute(
        select(DailyTodo).where(
            DailyTodo.user_id == current_user.id, DailyTodo.todo_date == target
        )
    )
    todos = result.scalars().all()

    personal = [t for t in todos if t.zone == "personal"]
    work = [t for t in todos if t.zone == "work"]
    total_done = sum(1 for t in todos if t.done)

    return DailyTodoSummary(
        date=target,
        total=len(todos),
        done=total_done,
        personalTotal=len(personal),
        personalDone=sum(1 for t in personal if t.done),
        workTotal=len(work),
        workDone=sum(1 for t in work if t.done),
        pending=len(todos) - total_done,
    )


@router.get("/calendar")
async def calendar_stats(
    year: int,
    month: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    日历月度统计 — 返回这个月每天完成情况。

    返回结构：{ "2026-12-01": {"done": 2, "pending": 1}, ... }
    前端据此判断每天显示绿点（全完成）/ 黄点（有遗留）。
    """
    # 构造月份前缀，如 "2026-12"
    prefix = f"{year:04d}-{month:02d}"

    result = await db.execute(
        select(DailyTodo).where(
            DailyTodo.user_id == current_user.id,
            DailyTodo.todo_date.like(f"{prefix}%"),  # 匹配该月所有日期
        )
    )
    todos = result.scalars().all()

    # 按日期聚合统计
    stats: dict[str, dict] = {}
    for t in todos:
        day = stats.setdefault(t.todo_date, {"done": 0, "pending": 0, "total": 0})
        day["total"] += 1
        if t.done:
            day["done"] += 1
        else:
            day["pending"] += 1

    return stats
