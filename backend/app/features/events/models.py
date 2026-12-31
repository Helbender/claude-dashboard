from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    Text,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.features.events.constants import ACTIVE_WINDOW_MINUTES


class Session(Base):
    """One Claude Code session. `id` is the session_id Claude Code sends."""

    __tablename__ = "session"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    cwd: Mapped[str] = mapped_column(Text, index=True)
    model: Mapped[str | None] = mapped_column(Text)
    # Name the user gave it, or its first prompt (redacted)
    title: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_event_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_working: Mapped[bool] = mapped_column(server_default=false())
    turn_ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Read from the transcript at the end of each turn (see usage.py)
    input_tokens: Mapped[int] = mapped_column(BigInteger, server_default="0")
    output_tokens: Mapped[int] = mapped_column(BigInteger, server_default="0")
    cache_read_tokens: Mapped[int] = mapped_column(BigInteger, server_default="0")
    cache_write_tokens: Mapped[int] = mapped_column(BigInteger, server_default="0")
    context_tokens: Mapped[int | None] = mapped_column(BigInteger)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))

    @property
    def is_active(self) -> bool:
        # A closed terminal window may never send SessionEnd: silence counts as the end
        window = timedelta(minutes=ACTIVE_WINDOW_MINUTES)
        return self.ended_at is None and datetime.now(UTC) - self.last_event_at < window


class Event(Base):
    __tablename__ = "event"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("session.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    tool_name: Mapped[str | None] = mapped_column(Text)
    tool_use_id: Mapped[str | None] = mapped_column(Text)
    agent_id: Mapped[str | None] = mapped_column(Text)
    agent_type: Mapped[str | None] = mapped_column(Text)
    # Skill, slash command or agent this event used
    item: Mapped[str | None] = mapped_column(Text)
    # Redacted one-liner: the full tool arguments are never stored
    summary: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        Index("event_session_id_id_idx", "session_id", "id"),
        Index("event_item_idx", "item", postgresql_where=item.is_not(None)),
    )
