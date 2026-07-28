"""User SQLAlchemy 模型。"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import String, text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class UserRole(StrEnum):
    ADMIN = "admin"
    MANAGER = "manager"
    TECHNICIAN = "technician"


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(
        String(20),
        default=UserRole.TECHNICIAN.value,
        server_default=text("'technician'"),
    )
    display_name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(
        default=datetime.utcnow,
        server_default=text("now()"),
    )

    def to_response(self) -> "UserResponse":
        from .schemas import UserResponse

        return UserResponse(
            id=str(self.id),
            username=self.username,
            role=self.role,
            display_name=self.display_name,
            is_active=self.is_active,
            created_at=self.created_at.isoformat() if self.created_at else None,
        )
