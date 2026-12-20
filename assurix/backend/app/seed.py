"""Import only CodeBharat PS2 fictional source records. Run from backend with python -m app.seed."""
from collections import Counter
from .meridian import PARAMETERS, working_day
import csv
import json
from datetime import date, datetime, timezone, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from . import config, db
from .models import (
    Budget, Delegation, Department, HistoricalCase, PastCase, Policy, Request, User, Vendor,
)

EXPECTED = {
    User: 18, Department: 7, Budget: 7, Vendor: 10, Delegation: 1,
    Policy: 10, Request: 31, HistoricalCase: 300, PastCase: 2475,
}


# The event kit has no numeric department IDs or dated budget snapshot.
# Use its listed department order and the first working day of its demo month.
SNAPSHOT = date(2026, 12, 1)
IST = timezone(timedelta(hours=5, minutes=30))
APPROVAL_ROLES = {
    "manager_approval": "Line Manager", "dept_head_approval": "Department Head",
    "finance_approval": "Finance Head", "director_approval": "Director",
}


def utc(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=IST)
    return stamp.astimezone(timezone.utc).replace(tzinfo=None)


def load(root):
    def read(path):
        return json.loads((root / path).read_text(encoding="utf-8-sig"))

    def rows(path):
        with (root / path).open(encoding="utf-8-sig", newline="") as stream:
            yield from csv.DictReader(stream)

    company = read("org/company.json")
    if company["company"] != "Meridian Components Pvt Ltd (fictional)":
        raise ValueError("Expected the CodeBharat PS2 Meridian kit")
    ids = {name: f"D{i:02}" for i, name in enumerate(company["departments"], 1)}
    data = {model: [] for model in EXPECTED}
    heads = {}
    people = {}
    for u in rows("org/employees.csv"):
        dept = u["department"]
        if dept not in ids and dept != "Management":
            raise ValueError(f"Unknown department {dept}")
        if u["role"].endswith(" Head"):
            if dept in heads:
                raise ValueError(f"Multiple heads for {dept}")
            heads[dept] = u["id"]
        start = date.fromisoformat(u["on_leave_from"]) if u["on_leave_from"] else None
        end = date.fromisoformat(u["on_leave_to"]) if u["on_leave_to"] else None
        user = dict(id=u["id"], name=u["name"], department=dept, department_id=ids.get(dept),
                    role=u["role"], manager_id=u["reports_to"] or None, leave_start=start,
                    leave_end=end, delegate_id=u["delegate"] or None)
        people[u["id"]] = user
        data[User].append(user)
        if u["delegate"]:
            if not start or not end or start > end:
                raise ValueError("Delegation requires valid leave dates")
            data[Delegation].append(dict(approver_id=u["id"], delegate_id=u["delegate"],
                                         valid_from=start, valid_to=end, scope="leave_approval"))
    for b in rows("org/budgets_2026Q4.csv"):
        dept = b["department"]
        total, spent, balance = (int(b[k + "_inr"]) for k in ("allocated", "spent", "remaining"))
        if total - spent != balance or min(balance, spent) < 0:
            raise ValueError(f"Invalid Q4 balance for {dept}")
        data[Department].append(dict(id=ids[dept], name=dept, head_id=heads[dept],
                                     budget_total=total, budget_remaining=balance))
        data[Budget].append(dict(department_id=ids[dept], currency="INR", budget_total=total,
                                 budget_spent=spent, budget_remaining=balance, as_of=SNAPSHOT))
    data[Vendor] = list(rows("org/vendors.csv"))
    for file in sorted((root / "policies").glob("P??_*.md")):
        markdown = file.read_text(encoding="utf-8-sig")
        _, code, title = markdown.splitlines()[0].split(" ", 2)
        if code.replace("-", "") != file.name[:3]:
            raise ValueError(f"Policy code mismatch: {file}")
        rule = dict(title=title, source=file.name, parameters=PARAMETERS[code])
        data[Policy].append(dict(code=code, title=title, rule_text=markdown, structured_rule=rule))

    for r in read("requests/inbox.json"):
        person = people[r["from_id"]]
        if person["name"] != r["from"]:
            raise ValueError(f"Invalid sender on {r['id']}")
        data[Request].append(dict(
            id=r["id"], source_id=r["id"], requester_id=person["id"],
            department=person["department"], department_id=person["department_id"],
            subject=r["subject"], raw_text=r["body"], source_created_at=r["received_at"],
            created_at=utc(r["received_at"]), request_date=date.fromisoformat(r["received_at"][:10]),
            status="SUBMITTED"))

    # The history identifies step owners by team only. It never identifies
    # individual buyers, vendors, or the department requesting the purchase.
    cases = {}
    sequences = Counter()
    for s in rows("history/past_cases.csv"):
        cid = s["case_id"]
        ready, start, end = map(utc, (s["became_ready_at"], s["work_started_at"], s["completed_at"]))
        case = cases.setdefault(cid, dict(case_id=cid, amount=int(s["amount_inr"]),
                                         currency="INR", created_at=ready, completed_at=ready))
        if not case["completed_at"] <= ready <= start <= end or int(s["amount_inr"]) != case["amount"]:
            raise ValueError(f"Inconsistent step history for {cid}")
        case.update(completed_at=end, outcome=s["outcome"])
        sequences[cid] += 1
        role = APPROVAL_ROLES.get(s["step"])
        due = working_day(ready, 2) if role else None
        data[PastCase].append(dict(case_id=cid, sequence=sequences[cid], step=s["step"],
            owner_role=role or s["department"], owner_id=None, source_department=s["department"],
            ready_at=ready, started_at=start, completed_at=end, outcome=s["outcome"],
            wait_hours=(start-ready).total_seconds()/3600, work_hours=(end-start).total_seconds()/3600,
            sla_hours=(due-ready).total_seconds()/3600 if due else None))
    data[HistoricalCase] = list(cases.values())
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
                    if model is Vendor and field == "status" and value == "pending_onboarding" and saved[field] == "approved":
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
    print("CodeBharat PS2 | Meridian Components | fictional company")
    print(json.dumps(reset() if args.reset else seed(), sort_keys=True))
    print("Verified source records, SQLite integrity and foreign keys.")