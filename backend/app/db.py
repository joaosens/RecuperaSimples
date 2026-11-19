"""Engine SQLModel e gerenciamento de sessões (SQLite offline-ready ou PostgreSQL)."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import text
from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings


def _build_engine():
    settings = get_settings()
    db_url = settings.DATABASE_URL
    if db_url.startswith("postgres://"):
        db_url = "postgresql+psycopg://" + db_url[len("postgres://") :]
    elif db_url.startswith("postgresql://"):
        db_url = "postgresql+psycopg://" + db_url[len("postgresql://") :]
    connect_args = (
        {"check_same_thread": False}
        if db_url.startswith("sqlite")
        else {}
    )
    return create_engine(db_url, echo=False, connect_args=connect_args)


engine = _build_engine()


def _run_sqlite_column_migrations() -> None:
    """Apply idempotent column additions on existing SQLite tables."""
    if not str(engine.url).startswith("sqlite"):
        return
    migrations = {
        "audit_cases": [
            ("tenant_id", "INTEGER"),
            ("payment_status", "VARCHAR(24) NOT NULL DEFAULT 'LOCKED'"),
            ("payment_provider", "VARCHAR(32)"),
            ("external_charge_id", "VARCHAR(96)"),
            ("pix_copy_paste", "VARCHAR(512)"),
            ("pix_qr_base64", "TEXT"),
            ("checkout_attempts", "INTEGER NOT NULL DEFAULT 0"),
            ("white_label_firm_name", "VARCHAR(200)"),
            ("white_label_firm_cnpj", "VARCHAR(14)"),
        ],
    }
    with engine.begin() as conn:
        for table_name, cols in migrations.items():
            rows = conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
            if not rows:
                continue
            existing_cols = {row[1] for row in rows}
            for col_name, col_def in cols:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))
        conn.execute(
            text(
                "UPDATE audit_cases SET payment_status = 'PAID' "
                "WHERE is_unlocked = 1 AND (payment_status IS NULL OR payment_status = 'LOCKED')"
            )
        )


def init_db() -> None:
    """Create all SQLModel tables if they do not exist and run idempotent migrations."""
    import app.models.entities  # noqa: F401

    SQLModel.metadata.create_all(engine)
    _run_sqlite_column_migrations()


def get_session() -> Generator[Session, None, None]:
    """Yield a SQLModel database session."""
    with Session(engine) as session:
        yield session
