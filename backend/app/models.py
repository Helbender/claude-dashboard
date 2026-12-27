"""Imports every feature's models so Base.metadata knows all tables (Alembic autogenerate).

Add one line per feature that has a models.py, e.g.:
    from app.features.posts import models as posts_models  # noqa: F401
"""

from app.core.database import Base

__all__ = ["Base"]
