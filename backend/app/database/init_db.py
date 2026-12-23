
"""
TaskMind database initialization.

Database schema changes are managed exclusively through Alembic.
Do not create database tables directly from this module.
"""


def create_tables() -> None:
    raise RuntimeError(
        "Direct database table creation is disabled. "
        "Use Alembic migrations instead."
    )
