import uuid

from pydantic import BaseModel, EmailStr

from app.models.role import UserRole


class UserRead(BaseModel):
    id: uuid.UUID
    email: EmailStr
    display_name: str
    role: UserRole
    is_active: bool

    model_config = {"from_attributes": True}
