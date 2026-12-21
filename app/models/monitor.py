from datetime import datetime
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Identity,
    Integer,
    String,
    Text,
    text,
)

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Monitor(Base):
    check_results: Mapped[list["CheckResultModel"]] = relationship(
    back_populates="monitor",
    cascade="all, delete-orphan",
    passive_deletes=True,
    )
    __tablename__ = "monitors"
    __table_args__ = (
        CheckConstraint(
            "char_length(name) >= 1",
            name="ck_monitors_name_min_length",
        ),
        CheckConstraint(
            "interval_seconds >= 10 AND interval_seconds <= 3600",
            name="ck_monitors_interval_seconds_range",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        Identity(always=False),
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    interval_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("60"),
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("true"),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
