"""
app/database/base.py

Re-exports SQLModel so all model files import from one place.
Place any shared mixin classes here (e.g. TimestampMixin, UUIDMixin).
"""

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class TimestampMixin(SQLModel):
    """
    Adds created_at / updated_at columns to any table model.

    Usage::

        class Job(TimestampMixin, table=True):
            ...
    """
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    updated_at: Optional[datetime] = Field(default=None)
