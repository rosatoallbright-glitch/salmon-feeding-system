"""FeedingRecord / GrowthRecord SQLAlchemy 模型：投喂记录与生长（称重）记录。"""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    Computed,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    TIMESTAMP,
    Text,
    text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class FeedingRecord(Base):
    __tablename__ = "feeding_records"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    pool_id: Mapped[UUID] = mapped_column(ForeignKey("pools.id", ondelete="CASCADE"), index=True)
    record_time: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=text("now()"),
    )
    temperature: Mapped[float | None] = mapped_column(Numeric(5, 2))
    avg_body_weight: Mapped[float] = mapped_column(Numeric(8, 2))
    fish_count: Mapped[int] = mapped_column(Integer)
    suggested_amount: Mapped[float] = mapped_column(Numeric(10, 3))
    actual_amount: Mapped[float] = mapped_column(Numeric(10, 3))
    deviation_rate: Mapped[float | None] = mapped_column(Numeric(6, 3))
    is_abnormal: Mapped[bool | None] = mapped_column(
        Boolean,
        Computed("ABS(deviation_rate) > 15", persisted=True),
        nullable=True,
    )
    operator: Mapped[str] = mapped_column(String(50))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    def to_response(self) -> "FeedingRecordResponse":
        from .schemas import FeedingRecordResponse
        return FeedingRecordResponse(
            id=str(self.id),
            pool_id=str(self.pool_id),
            record_time=self.record_time.isoformat() if self.record_time else None,
            temperature=float(self.temperature) if self.temperature is not None else None,
            avg_body_weight=float(self.avg_body_weight),
            fish_count=self.fish_count,
            suggested_amount=float(self.suggested_amount),
            actual_amount=float(self.actual_amount),
            deviation_rate=float(self.deviation_rate) if self.deviation_rate is not None else None,
            is_abnormal=bool(self.is_abnormal) if self.is_abnormal is not None else False,
            operator=self.operator,
            note=self.note,
            created_at=self.created_at.isoformat() if self.created_at else None,
        )


class GrowthRecord(Base):
    __tablename__ = "growth_records"
    __table_args__ = (UniqueConstraint("pool_id", "record_date", name="uq_growth_pool_date"),)

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    pool_id: Mapped[UUID] = mapped_column(ForeignKey("pools.id", ondelete="CASCADE"), index=True)
    record_date: Mapped[date] = mapped_column(Date)
    avg_weight: Mapped[float] = mapped_column(Numeric(8, 2))
    sample_count: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    def to_response(self) -> "GrowthRecordResponse":
        from .schemas import GrowthRecordResponse
        return GrowthRecordResponse(
            id=str(self.id),
            pool_id=str(self.pool_id),
            record_date=self.record_date.isoformat(),
            avg_weight=float(self.avg_weight),
            sample_count=self.sample_count,
            created_at=self.created_at.isoformat() if self.created_at else None,
        )