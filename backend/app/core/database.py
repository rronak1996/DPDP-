"""SQLAlchemy 2.x asynchronous database setup and session management."""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings
from app.core.logging import logger

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency providing a transactional async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Initializes tables for local development if not yet created."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        def _migrate(sync_conn):
            try:
                cursor = sync_conn.connection.cursor()
                
                # 1. Scans migrations
                cursor.execute("PRAGMA table_info(scans)")
                existing_scans = {row[1] for row in cursor.fetchall()}
                scan_cols = [
                    ("error_code", "VARCHAR(64)"),
                    ("step_index", "INTEGER DEFAULT 0"),
                    ("evidence_score", "INTEGER"),
                    ("assessment_coverage", "INTEGER"),
                    ("determination_status", "VARCHAR(64)"),
                    ("assessment_confidence", "VARCHAR(32)"),
                    ("organisation_profile", "JSON"),
                    ("scope_metadata", "JSON"),
                    ("control_results", "JSON"),
                ]
                for col_name, col_type in scan_cols:
                    if col_name not in existing_scans:
                        cursor.execute(f"ALTER TABLE scans ADD COLUMN {col_name} {col_type}")

                # 2. Findings migrations
                cursor.execute("PRAGMA table_info(findings)")
                existing_findings = {row[1] for row in cursor.fetchall()}
                finding_cols = [
                    ("control_id", "VARCHAR(64)"),
                    ("impact", "TEXT"),
                    ("severity", "VARCHAR(32)"),
                    ("evidence_type", "VARCHAR(64)"),
                    ("verification_method", "VARCHAR(64)"),
                    ("requires_human_review", "BOOLEAN DEFAULT 0"),
                ]
                for col_name, col_type in finding_cols:
                    if col_name not in existing_findings:
                        cursor.execute(f"ALTER TABLE findings ADD COLUMN {col_name} {col_type}")

                # 3. Evidence migrations
                cursor.execute("PRAGMA table_info(evidence)")
                existing_ev = {row[1] for row in cursor.fetchall()}
                ev_cols = [
                    ("control_id", "VARCHAR(64)"),
                    ("evidence_type", "VARCHAR(64)"),
                    ("source_url", "VARCHAR(2048)"),
                    ("page_url", "VARCHAR(2048)"),
                    ("source_type", "VARCHAR(64)"),
                    ("dom_selector", "VARCHAR(512)"),
                    ("extraction_method", "VARCHAR(64)"),
                ]
                for col_name, col_type in ev_cols:
                    if col_name not in existing_ev:
                        cursor.execute(f"ALTER TABLE evidence ADD COLUMN {col_name} {col_type}")

            except Exception as e:
                logger.warning(f"Schema check migration notice: {e}")

        await conn.run_sync(_migrate)
    logger.info("Database schema initialized successfully.")
