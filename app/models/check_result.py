from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class CheckResultModel(Base):

    __tablename__ = "check_results"

    __table_args__ = (
        CheckConstraint(
            "status_code IS NULL OR "
            "(status_code >= 100 AND status_code <= 599)",
            name="ck_check_results_status_code_range",
        ),
        CheckConstraint(
            "response_time_ms >= 0",
            name="ck_check_results_response_time_non_negative",
        ),
        Index(
            "ix_check_results_monitor_id_checked_at",
            "monitor_id",
            "checked_at",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        Identity(always=False),
        primary_key=True,
    )

    monitor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("monitors.id", ondelete="CASCADE"),
        nullable=False,
    )

    status_code: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    response_time_ms: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    is_success: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    monitor: Mapped["Monitor"] = relationship(
        back_populates="check_results",
    )