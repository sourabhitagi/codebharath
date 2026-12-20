"""Detached, deeply immutable inputs for policy evaluation."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from statistics import median
from types import MappingProxyType
from typing import Mapping

from sqlalchemy import select

from .. import config
from ..models import Budget, Delegation, Department, PastCase, Policy, User, Vendor


def freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({k: freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(map(freeze, value))
    return value


@dataclass(frozen=True)
class ReferenceData:
    users: Mapping
    departments: Mapping
    vendors: Mapping
    delegations: tuple
    rules: Mapping
    medians: Mapping
    as_of: date


def load(session):
    """Project columns directly so pending ORM edits neither flush nor leak into the snapshot."""
    def rows(*columns):
        return [dict(row) for row in session.execute(select(*columns)).mappings()]

    def lookup(records):
        result = {}
        for row in records:
            for alias in (row["id"], row["name"].strip().casefold()):
                if alias in result and result[alias]["id"] != row["id"]:
                    raise ValueError(f"Ambiguous reference: {alias}")
                result[alias] = row
        return freeze(result)

    with session.no_autoflush:
        people = rows(User.id, User.name, User.role, User.department_id, User.manager_id,
                      User.delegate_id, User.leave_start, User.leave_end)
        departments = rows(Department.id, Department.name, Department.head_id,
                           Department.budget_remaining)
        vendors = rows(Vendor.id, Vendor.name, Vendor.category, Vendor.status)
        grants = rows(Delegation.approver_id, Delegation.delegate_id, Delegation.scope,
                      Delegation.valid_from, Delegation.valid_to)
        rules = {r["code"]: r["structured_rule"]["parameters"]
                 for r in rows(Policy.code, Policy.structured_rule)}
        if set(rules) != {f"P-{i:02}" for i in range(1, 11)}:
            raise ValueError("Expected ten seeded ASSURIX policies")
        dates = {r["as_of"] for r in rows(Budget.as_of)}
        if not config.DEMO_NOW and len(dates) != 1:
            raise ValueError("Provide DEMO_NOW or a single budget snapshot date")
        waits = defaultdict(list)
        for role, hours in session.execute(select(PastCase.owner_role, PastCase.wait_hours)
                .where(PastCase.step.in_(("manager_approval", "dept_head_approval", "finance_approval", "director_approval")), PastCase.wait_hours.is_not(None))):
            waits[role].append(hours)
    return ReferenceData(
        users=freeze({u["id"]: u for u in people}),
        departments=lookup(departments), vendors=lookup(vendors), delegations=freeze(grants),
        rules=freeze(rules), medians=freeze({k: median(v) for k, v in waits.items()}),
        as_of=config.DEMO_NOW or next(iter(dates)),
    )