from typing import Literal

from pydantic import BaseModel, Field

HumanRole = Literal["admin", "catalog_manager", "analyst", "logistics", "customer"]


class UserCreate(BaseModel):
    email: str = Field(min_length=3, pattern=r"^[^@\s]+@[^@\s]+$")
    password: str = Field(min_length=8, max_length=72)
    roles: list[HumanRole] = Field(min_length=1)


class RoleAssignment(BaseModel):
    user_id: int = Field(ge=1)
    role: HumanRole


class UserOut(BaseModel):
    id: int
    email: str
    is_active: bool
    roles: list[str]
