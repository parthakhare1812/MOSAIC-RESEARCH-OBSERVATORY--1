from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import Base, engine
from database import models  # noqa: F401 - registers all ORM models


class DatabaseManager:
    """Owns local PostgreSQL initialization and basic database operations."""

    @staticmethod
    def initialize(create_tables: bool = True) -> None:
        """Enable pgvector and optionally create all ORM tables."""
        try:
            with engine.begin() as connection:
                connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            if create_tables:
                Base.metadata.create_all(bind=engine)
        except SQLAlchemyError as exc:
            raise RuntimeError(
                "Could not initialize MOSAIC database. Check PostgreSQL is running, "
                "DATABASE_URL is correct, and the database user can create extensions."
            ) from exc

    @staticmethod
    def check_connection() -> bool:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            return False

    @staticmethod
    def table_names() -> list[str]:
        from sqlalchemy import inspect
        return sorted(inspect(engine).get_table_names())

    @staticmethod
    def reset_tables(confirm: bool = False) -> None:
        """Drop and recreate MOSAIC tables; requires explicit confirmation."""
        if not confirm:
            raise ValueError("Pass confirm=True to drop and recreate all MOSAIC tables.")
        Base.metadata.drop_all(bind=engine)
        DatabaseManager.initialize(create_tables=True)
