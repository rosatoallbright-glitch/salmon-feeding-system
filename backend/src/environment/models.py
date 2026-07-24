"""EnvironmentData SQLAlchemy 模型：环境时序表（TimescaleDB hypertable）。"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

if TYPE_CHECKING:
    from .schemas import EnvPointResponse

from ..database import Base


class EnvSource(StrEnum):
    SIMULATOR = "simulator"
    MANUAL = "manual"
    SENSOR = "sensor"  # M5 真实外设接入预留


class EnvironmentData(Base):
    __tablename__ = "environment_data"

    time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        primary_key=True,
        server_default=text("now()"),
    )
    pool_id: Mapped[UUID] = mapped_column(
        ForeignKey("pools.id", ondelete="CASCADE"),
        primary_key=True,
    )
    temperature: Mapped[float | None] = mapped_column(Numeric(5, 2))
    dissolved_oxygen: Mapped[float | None] = mapped_column(Numeric(5, 2))
    ph: Mapped[float | None] = mapped_column(Numeric(4, 2))
    ammonia_nitrogen: Mapped[float | None] = mapped_column(Numeric(6, 4))
    source: Mapped[str] = mapped_column(
        String(20),
        default=EnvSource.SIMULATOR.value,
        server_default=text("'simulator'"),
    )

    def to_response(self) -> "EnvPointResponse":
        from .schemas import EnvPointResponse

        return EnvPointResponse(
            time=self.time.isoformat() if self.time else None,
            pool_id=str(self.pool_id),
            temperature=(
                float(self.temperature) if self.temperature is not None else None
            ),
            dissolved_oxygen=(
                float(self.dissolved_oxygen)
                if self.dissolved_oxygen is not None
                else None
            ),
            ph=float(self.ph) if self.ph is not None else None,
            ammonia_nitrogen=(
                float(self.ammonia_nitrogen)
                if self.ammonia_nitrogen is not None
                else None
            ),
            source=self.source,
        )
