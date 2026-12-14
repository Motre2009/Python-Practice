from database import get_session
from fastapi import Depends, FastAPI, HTTPException
from models import Tag, Task, TaskStatus, User
from schemas import (
    TagCreate,
    TagRead,
    TaskCreate,
    TaskRead,
    TaskStatusUpdate,
    UserCreate,
    UserRead,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

app = FastAPI(title="TaskForge")


async def _load_task(session: AsyncSession, task_id: int) -> Task:
    result = await session.execute(
        select(Task).options(selectinload(Task.tags)).where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.post("/users", response_model=UserRead, status_code=201)
async def create_user(
    payload: UserCreate,
    session: AsyncSession = Depends(get_session),
) -> User:
    existing = await session.scalar(
        select(User).where(
            (User.username == payload.username) | (User.email == payload.email)
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="User already exists")
    user = User(**payload.model_dump())
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@app.get("/users/{user_id}", response_model=UserRead)
async def read_user(
    user_id: int,
    session: AsyncSession = Depends(get_session),
) -> User:
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/tags", response_model=TagRead, status_code=201)
async def create_tag(
    payload: TagCreate,
    session: AsyncSession = Depends(get_session),
) -> Tag:
    existing = await session.scalar(select(Tag).where(Tag.name == payload.name))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Tag already exists")
    tag = Tag(name=payload.name)
    session.add(tag)
    await session.commit()
    await session.refresh(tag)
    return tag


@app.get("/tags", response_model=list[TagRead])
async def list_tags(
    session: AsyncSession = Depends(get_session),
) -> list[Tag]:
    tags = await session.scalars(select(Tag).order_by(Tag.id))
    return list(tags)


@app.post("/tasks", response_model=TaskRead, status_code=201)
async def create_task(
    payload: TaskCreate,
    session: AsyncSession = Depends(get_session),
) -> Task:
    owner = await session.get(User, payload.owner_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="Owner not found")
    task = Task(**payload.model_dump())
    session.add(task)
    await session.commit()
    return await _load_task(session, task.id)


@app.get("/tasks", response_model=list[TaskRead])
async def list_tasks(
    status: TaskStatus | None = None,
    session: AsyncSession = Depends(get_session),
) -> list[Task]:
    statement = select(Task).options(selectinload(Task.tags)).order_by(Task.id)
    if status is not None:
        statement = statement.where(Task.status == status)
    tasks = await session.scalars(statement)
    return list(tasks)


@app.get("/tasks/{task_id}", response_model=TaskRead)
async def read_task(
    task_id: int,
    session: AsyncSession = Depends(get_session),
) -> Task:
    return await _load_task(session, task_id)


@app.patch("/tasks/{task_id}/status", response_model=TaskRead)
async def update_task_status(
    task_id: int,
    payload: TaskStatusUpdate,
    session: AsyncSession = Depends(get_session),
) -> Task:
    task = await _load_task(session, task_id)
    task.status = payload.status
    await session.commit()
    return await _load_task(session, task_id)


@app.post("/tasks/{task_id}/tags/{tag_id}", response_model=TaskRead)
async def add_tag_to_task(
    task_id: int,
    tag_id: int,
    session: AsyncSession = Depends(get_session),
) -> Task:
    task = await _load_task(session, task_id)
    tag = await session.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(status_code=404, detail="Tag not found")
    if tag not in task.tags:
        task.tags.append(tag)
        await session.commit()
    return await _load_task(session, task_id)
