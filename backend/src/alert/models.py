"""Alert SQLAlchemy 模型：告警表（M3 规则引擎消费，M2 仅建表）。"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    pool_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("pools.id", ondelete="CASCADE"),
        nullable=True,
    )
    rule_code: Mapped[str] = mapped_column(String(30))
    level: Mapped[str] = mapped_column(String(10))
    metric: Mapped[str] = mapped_column(String(20))
    trigger_value: Mapped[float | None] = mapped_column(Numeric(10, 3))
    threshold: Mapped[float | None] = mapped_column(Numeric(10, 3))
    status: Mapped[str] = mapped_column(String(15), server_default=text("'active'"))
    triggered_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    recovered_at: Mapped[datetime | None] = mapped_column(nullable=True)
    acked_by: Mapped[str | None] = mapped_column(String(50), nullable=True)
    acked_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))