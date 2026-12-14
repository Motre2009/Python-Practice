from typing import Annotated, Literal

from database import Base, engine, get_db
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from models import Status, Tag, Task, User
from schemas import (
    TagCreate,
    TagRead,
    TaskCreate,
    TaskRead,
    TaskStats,
    TaskUpdate,
    UserCreate,
    UserRead,
    UserWithTasks,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

app = FastAPI(title="TaskForge API")

DbSession = Annotated[AsyncSession, Depends(get_db)]
TaskStatus = Literal["todo", "in_progress", "done"]


@app.on_event("startup")
async def on_startup() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _get_task(db: AsyncSession, task_id: int) -> Task:
    statement = (
        select(Task)
        .options(selectinload(Task.owner), selectinload(Task.tags))
        .where(Task.id == task_id)
    )
    task: Task | None = await db.scalar(statement)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


async def _get_user(db: AsyncSession, user_id: int) -> User:
    user: User | None = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@app.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(payload: UserCreate, db: DbSession) -> User:
    user = User(username=payload.username, email=payload.email)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@app.get("/users", response_model=list[UserRead])
async def list_users(db: DbSession) -> list[User]:
    users = await db.scalars(select(User).where(User.is_active.is_(True)).order_by(User.id))
    return list(users.all())


@app.get("/users/{user_id}", response_model=UserWithTasks)
async def get_user(user_id: int, db: DbSession) -> User:
    statement = (
        select(User)
        .options(
            selectinload(User.tasks).selectinload(Task.owner),
            selectinload(User.tasks).selectinload(Task.tags),
        )
        .where(User.id == user_id)
    )
    user: User | None = await db.scalar(statement)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@app.get("/users/{user_id}/tasks/stats", response_model=TaskStats)
async def user_tasks_stats(user_id: int, db: DbSession) -> TaskStats:
    await _get_user(db, user_id)
    statement = (
        select(Task.status, func.count(Task.id))
        .where(Task.owner_id == user_id)
        .group_by(Task.status)
    )
    rows = (await db.execute(statement)).all()
    counts: dict[Status, int] = {
        Status.TODO: 0,
        Status.IN_PROGRESS: 0,
        Status.DONE: 0,
    }
    for task_status, task_count in rows:
        counts[task_status] = task_count
    return TaskStats(
        todo=counts[Status.TODO],
        in_progress=counts[Status.IN_PROGRESS],
        done=counts[Status.DONE],
    )


@app.post("/tags", response_model=TagRead, status_code=status.HTTP_201_CREATED)
async def create_tag(payload: TagCreate, db: DbSession) -> Tag:
    tag = Tag(name=payload.name)
    db.add(tag)
    await db.commit()
    await db.refresh(tag)
    return tag


@app.get("/tags", response_model=list[TagRead])
async def list_tags(db: DbSession) -> list[Tag]:
    tags = await db.scalars(select(Tag).order_by(Tag.id))
    return list(tags.all())


@app.post("/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(payload: TaskCreate, db: DbSession) -> Task:
    await _get_user(db, payload.owner_id)
    tags: list[Tag] = []
    if payload.tag_ids:
        found_tags = await db.scalars(select(Tag).where(Tag.id.in_(payload.tag_ids)))
        tags = list(found_tags.all())
    task = Task(
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        owner_id=payload.owner_id,
        tags=tags,
    )
    db.add(task)
    await db.commit()
    return await _get_task(db, task.id)


@app.get("/tasks", response_model=list[TaskRead])
async def list_tasks(
    db: DbSession,
    status_filter: Annotated[TaskStatus | None, Query(alias="status")] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[Task]:
    statement = select(Task).options(selectinload(Task.owner), selectinload(Task.tags))
    if status_filter is not None:
        statement = statement.where(Task.status == Status(status_filter))
    statement = statement.order_by(Task.id).offset(offset).limit(limit)
    tasks = await db.scalars(statement)
    return list(tasks.all())


@app.get("/tasks/{task_id}", response_model=TaskRead)
async def get_task(task_id: int, db: DbSession) -> Task:
    return await _get_task(db, task_id)


@app.patch("/tasks/{task_id}", response_model=TaskRead)
async def update_task(task_id: int, payload: TaskUpdate, db: DbSession) -> Task:
    task = await _get_task(db, task_id)
    data = payload.model_dump(exclude_unset=True)
    if data.get("title") is not None:
        task.title = data["title"]
    if "description" in data:
        task.description = data["description"]
    if data.get("status") is not None:
        task.status = Status(data["status"])
    if data.get("priority") is not None:
        task.priority = data["priority"]
    if data.get("tag_ids") is not None:
        found_tags = await db.scalars(select(Tag).where(Tag.id.in_(data["tag_ids"])))
        task.tags = list(found_tags.all())
    await db.commit()
    return await _get_task(db, task_id)


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, db: DbSession) -> Response:
    task = await _get_task(db, task_id)
    await db.delete(task)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
