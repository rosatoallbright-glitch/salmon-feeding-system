"""批次管理 SQLAlchemy 模型。"""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class Batch(Base):
    __tablename__ = "batches"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(String(50))
    pool_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("pools.id", ondelete="SET NULL"), nullable=True
    )
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    initial_fish_count: Mapped[int] = mapped_column(Integer)
    initial_avg_weight: Mapped[float] = mapped_column(Numeric(8, 2))
    final_fish_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    final_avg_weight: Mapped[float | None] = mapped_column(Numeric(8, 2), nullable=True)
    mortality_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )
    status: Mapped[str] = mapped_column(
        String(20), default="active", server_default=text("'active'")
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        server_default=text("now()"),
        onupdate=text("now()"),
    )
