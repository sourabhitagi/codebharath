"""Cumulative department item allocation (procurement-period limit).

Pending and approved requests reserve quantity; rejected/blocked ones
release it. Enforced inside the submission transaction.
"""
import json
import os

from sqlalchemy import select

from ..errors import AppError
from ..models import Request

RESERVED_STATUSES = {"POLICY_CHECKED", "IN_PROGRESS", "WAITING_APPROVAL",
                     "APPROVED", "EXECUTING", "COMPLETED", "CHANGES_REQUESTED"}
PERIOD = os.getenv("ALLOCATION_PERIOD", "current procurement period")


def limits():
    raw = os.getenv("DEPARTMENT_ITEM_LIMITS")
    if raw:
        return {k.casefold(): int(v) for k, v in json.loads(raw).items()}
    return {"engineering:laptop": 2, "it security:laptop": 2}


def _key(department, item):
    item = (item or "").casefold()
    for key in limits():
        dept, _, needle = key.partition(":")
        if dept == (department or "").casefold() and needle in item:
            return key
    return None


def status(session, department, item, exclude_id=None):
    key = _key(department, item)
    if not key:
        return None
    limit = limits()[key]
    needle = key.partition(":")[2]
    rows = session.scalars(select(Request).where(
        Request.department == department, Request.intent == "purchase")).all()
    reserved = sum((r.quantity or 0) for r in rows
                   if r.id != exclude_id and r.status in RESERVED_STATUSES
                   and needle in (r.item or "").casefold())
    return {"department": department, "item": needle, "limit": limit,
            "reserved": reserved, "remaining": max(0, limit - reserved),
            "period": PERIOD}


def enforce(session, row):
    info = status(session, row.department, row.item, exclude_id=row.id)
    if info and info["reserved"] + (row.quantity or 0) > info["limit"]:
        raise AppError(
            409, "allocation_limit",
            f"Request rejected: {row.department} department has already reached its "
            f"maximum permitted allocation of {info['limit']} {info['item']}s for this "
            f"procurement period ({info['reserved']} reserved, {info['remaining']} remaining).",
            policy_code="P-04", detail={"allocation": info})
    return info
