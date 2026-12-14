from datetime import datetime
from typing import Literal

from models import Status
from pydantic import BaseModel, ConfigDict, EmailStr


class UserCreate(BaseModel):
    username: str
    email: EmailStr


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime


class TagCreate(BaseModel):
    name: str


class TagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    priority: int = 0
    owner_id: int
    tag_ids: list[int] = []


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: Literal["todo", "in_progress", "done"] | None = None
    priority: int | None = None
    tag_ids: list[int] | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: Status
    priority: int
    created_at: datetime
    updated_at: datetime
    owner_id: int
    owner: UserRead
    tags: list[TagRead]


class UserWithTasks(UserRead):
    tasks: list[TaskRead]


class TaskStats(BaseModel):
    todo: int
    in_progress: int
    done: int
