"""Imports every feature's models so Base.metadata knows all tables (Alembic autogenerate).

Add one line per feature that has a models.py.
"""

from app.core.database import Base
from app.features.events import models as events_models  # noqa: F401

__all__ = ["Base"]
