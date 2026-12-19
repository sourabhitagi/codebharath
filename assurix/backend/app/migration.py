"""Upgrade the empty foundation schema without resetting application data."""
from sqlalchemy import inspect


def upgrade(conn):
    inspector = inspect(conn)
    names = inspector.get_table_names()
    if "past_cases" in names:
        columns = {c["name"] for c in inspector.get_columns("past_cases")}
        if "sequence" not in columns:
            old = {"id", "case_id", "step", "wait_hours", "work_hours", "outcome"}
            if columns != old or conn.exec_driver_sql("SELECT 1 FROM past_cases LIMIT 1").first():
                raise RuntimeError("Legacy history requires explicit case and sequence mapping")
            # SQLite cannot add the case FK in-place. Only rebuild the empty placeholder.
            conn.exec_driver_sql("DROP TABLE past_cases")

    for table in ("users", "requests"):
        if table not in names:
            continue
        columns = {c["name"] for c in inspector.get_columns(table)}
        if "department_id" not in columns:
            conn.exec_driver_sql(
                f"ALTER TABLE {table} ADD COLUMN department_id VARCHAR REFERENCES departments(id)"
            )
            conn.exec_driver_sql(f"CREATE INDEX ix_{table}_department_id ON {table}(department_id)")
        if table == "requests":
            for name in ("subject", "source_created_at"):
                if name not in columns:
                    conn.exec_driver_sql(f"ALTER TABLE requests ADD COLUMN {name} TEXT")