from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import DATABASE_URL


class Base(DeclarativeBase):
    pass


def make_engine(url):
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def configure(connection, _):
        with connection:
            connection.execute("PRAGMA busy_timeout=5000")
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=WAL")

    return engine


engine = make_engine(DATABASE_URL)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as session:
        yield session


@contextmanager
def read_only(bind):
    """One consistent SQLite read transaction on an exclusively checked-out connection."""
    with bind.connect() as conn:
        sql = conn.exec_driver_sql
        previous = sql("PRAGMA query_only").scalar_one()
        try:
            sql("PRAGMA query_only=ON")
            if sql("PRAGMA query_only").scalar_one() != 1:
                raise RuntimeError("SQLite read-only mode unavailable")
            sql("BEGIN")
            with Session(bind=conn, autoflush=False) as session:
                yield session
        finally:
            # SQLite pragmas survive rollback. Never return a poisoned connection to the pool.
            try:
                conn.rollback()
                if not previous:
                    sql("PRAGMA query_only=OFF")
            except Exception:
                conn.invalidate()
                raise


def initialize(bind=engine):
    from . import models
    from .migration import upgrade
    with bind.begin() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        upgrade(conn)
        Base.metadata.create_all(conn)
        # INSERT OR REPLACE otherwise bypasses SQLite's delete trigger by default.
        conn.exec_driver_sql("""
            CREATE TRIGGER IF NOT EXISTS audit_no_replace
            BEFORE INSERT ON audit_log
            WHEN EXISTS (SELECT 1 FROM audit_log WHERE id = NEW.id)
            BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END
        """)
        for operation in ("UPDATE", "DELETE"):
            conn.exec_driver_sql(f"""
                CREATE TRIGGER IF NOT EXISTS audit_no_{operation}
                BEFORE {operation} ON audit_log
                BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END
            """)