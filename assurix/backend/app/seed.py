"""Import only synthetic v1 source records. Run from backend with python -m app.seed."""
import csv
import json
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from . import config, db
from .models import (
    Budget, Delegation, Department, HistoricalCase, PastCase, Policy, Request, User, Vendor,
)

EXPECTED = {
    User: 18, Department: 7, Budget: 7, Vendor: 10, Delegation: 4,
    Policy: 10, Request: 31, HistoricalCase: 300, PastCase: 2475,
}


def utc(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None:
        raise ValueError("Missing source timezone")
    return dt.astimezone(timezone.utc).replace(tzinfo=None)


def load(root):
    def read(path):
        return json.loads((root / path).read_text(encoding="utf-8"))

    def rows(path):
        with (root / path).open(encoding="utf-8-sig", newline="") as stream:
            return [{k: v or None for k, v in row.items()} for row in csv.DictReader(stream)]

    company = read("org/company.json")
    rules = read("policies/rules.json")
    for source in (company, rules):
        if source["synthetic"] is not True or source["official"] is not False or source["currency"] != "INR":
            raise ValueError("Expected synthetic development data in INR")
    data = {model: [] for model in EXPECTED}
    budgets = rows("org/budgets.csv")
    for b in budgets:
        for key in ("budget_total", "budget_spent", "budget_remaining"):
            b[key] = int(b[key])
        b["as_of"] = date.fromisoformat(b["as_of"])
        if b["currency"] != "INR" or b["as_of"].isoformat() != company["budget_snapshot_as_of"]:
            raise ValueError("Budget snapshot mismatch")
    data[Budget] = budgets
    balances = {b["department_id"]: b for b in budgets}
    departments = rows("org/departments.csv")
    for d in departments:
        budget = balances[d["id"]]
        d.update(budget_total=budget["budget_total"], budget_remaining=budget["budget_remaining"])
    data[Department] = departments
    names = {d["id"]: d["name"] for d in departments}

    users = rows("org/employees.csv")
    for u in users:
        u["department"] = names[u["department_id"]]
        for source, target in (("leave_from", "leave_start"), ("leave_to", "leave_end")):
            value = u.pop(source)
            u[target] = date.fromisoformat(value) if value else None
    data[User] = users
    membership = {u["id"]: u["department_id"] for u in users}
    data[Vendor] = rows("org/vendors.csv")
    data[Delegation] = rows("org/delegations.csv")
    for d in data[Delegation]:
        for field in ("valid_from", "valid_to"):
            d[field] = date.fromisoformat(d[field])

    for number in range(1, 11):
        code = f"P-{number:02}"
        rule = rules["rules"][code]
        markdown = (root / "policies" / (code + ".md")).read_text(encoding="utf-8")
        data[Policy].append(dict(code=code, title=rule["title"], rule_text=markdown,
                                 structured_rule=rule))

    for r in read("requests/inbox.json"):
        dept = r["department_id"]
        if membership[r["requester_id"]] != dept:
            raise ValueError(f"Requester department mismatch for {r['id']}")
        data[Request].append(dict(
            id=r["id"], source_id=r["id"], requester_id=r["requester_id"],
            department_id=dept, department=names[dept], subject=r["subject"],
            raw_text=r["raw_text"], source_created_at=r["created_at"],
            created_at=utc(r["created_at"]), request_date=datetime.fromisoformat(r["created_at"]).date(),
            status="SUBMITTED",
        ))

    data[HistoricalCase] = rows("history/cases.csv")
    for case in data[HistoricalCase]:
        case["amount"] = int(case["amount"])
        for field in ("created_at", "completed_at"):
            case[field] = utc(case[field])
    data[PastCase] = rows("history/past_cases.csv")
    for step in data[PastCase]:
        step["sequence"] = int(step["sequence"])
        for field in ("ready_at", "started_at", "completed_at"):
            step[field] = utc(step[field])
        for field in ("wait_hours", "work_hours", "sla_hours"):
            step[field] = float(step[field]) if step[field] is not None else None
    return data


def seed(bind=db.engine, root=config.DATA_DIR):
    data = load(root)
    db.initialize(bind)
    counts = {}
    with bind.begin() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        # Department heads and employee memberships reference one another.
        conn.exec_driver_sql("PRAGMA defer_foreign_keys=ON")
        for model, records in data.items():
            table = model.__table__
            keys = ["case_id", "sequence"] if model is PastCase else list(table.primary_key.columns.keys())
            identities = {tuple(row[k] for k in keys) for row in records}
            if len(records) != EXPECTED[model] or len(identities) != len(records):
                raise ValueError(f"Wrong count or duplicate key in {table.name}")
            stmt = insert(table).on_conflict_do_nothing(index_elements=keys)
            conn.execute(stmt, records)
            stored = {tuple(row[k] for k in keys): row for row in conn.execute(select(table)).mappings()}
            # Verify source values while preserving editable application fields.
            for record in records:
                identity = tuple(record[k] for k in keys)
                saved = stored[identity]
                for field, value in record.items():
                    if model is Department and field in ("budget_remaining", "budget_total"):
                        continue
                    if model is Request and field == "status":
                        continue
                    if saved[field] != value:
                        raise ValueError(f"Source conflict in {table.name} {identity} field {field}")
            counts[table.name] = len(stored)
        errors = conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
        if errors:
            raise ValueError(f"Invalid references: {errors[:5]}")
        if conn.exec_driver_sql("PRAGMA integrity_check").scalars().all() != ["ok"]:
            raise ValueError("SQLite integrity check failed")
    return counts


def reset(bind=db.engine):
    """Build and validate a replacement before touching the selected development DB."""
    import sqlite3
    import tempfile
    from pathlib import Path

    target = bind.url.database
    if not target or target == ":memory:":
        raise ValueError("Reset requires a file-backed development database")
    with tempfile.TemporaryDirectory() as tmp:
        staged = db.make_engine("sqlite:///" + (Path(tmp) / "seed.db").as_posix())
        try:
            counts = seed(staged)
            bind.dispose()
            with staged.connect() as source:
                dest = sqlite3.connect(target)
                try:
                    source.connection.driver_connection.backup(dest)
                finally:
                    dest.close()
            return counts
        finally:
            staged.dispose()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true",
                        help="Replace the entire selected development database. Discards live records.")
    args = parser.parse_args()
    print("Synthetic development data only")
    print(json.dumps(reset() if args.reset else seed(), sort_keys=True))
    print("Verified source records, SQLite integrity and foreign keys.")