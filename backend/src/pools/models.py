"""Pool SQLAlchemy 模型：养殖池元数据。"""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class PoolStatus(StrEnum):
    EMPTY = "empty"
    STOCKED = "stocked"
    ACTIVE = "active"
    HARVESTED = "harvested"


class Pool(Base):
    __tablename__ = "pools"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    zone: Mapped[str] = mapped_column(String(50), server_default=text("'A区'"))
    fish_species: Mapped[str] = mapped_column(
        String(50), server_default=text("'大西洋鲑'")
    )
    stocking_date: Mapped[date] = mapped_column(Date)
    stocking_count: Mapped[int] = mapped_column(Integer)
    initial_avg_weight: Mapped[float] = mapped_column(Numeric(8, 2))
    current_avg_weight: Mapped[float] = mapped_column(Numeric(8, 2))
    status: Mapped[str] = mapped_column(
        String(20),
        default=PoolStatus.STOCKED.value,
        server_default=text("'stocked'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=text("now()"),
    )
    batch_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("batches.id", ondelete="SET NULL"), nullable=True
    )

    def to_response(self) -> "PoolResponse":
        from .schemas import PoolResponse

        return PoolResponse(
            id=str(self.id),
            name=self.name,
            zone=self.zone,
            fish_species=self.fish_species,
            stocking_date=self.stocking_date.isoformat(),
            stocking_count=self.stocking_count,
            initial_avg_weight=float(self.initial_avg_weight),
            current_avg_weight=float(self.current_avg_weight),
            status=self.status,
            created_at=self.created_at.isoformat() if self.created_at else None,
        )
