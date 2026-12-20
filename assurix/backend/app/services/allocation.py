"""Cumulative department item allocation (procurement-period limit).

Pending, approved and completed purchases count once. A failed tool call
retains its reservation for retry. Enforced inside the submission transaction.
"""
import json
import os
import re

from sqlalchemy import and_, or_, select

from ..errors import AppError
from ..models import Request

RESERVED_STATUSES = {"POLICY_CHECKED", "IN_PROGRESS", "WAITING_APPROVAL",
                     "APPROVED", "EXECUTING", "COMPLETED", "CHANGES_REQUESTED"}
PERIOD = os.getenv("ALLOCATION_PERIOD", "current procurement period")


LAPTOP_LIMIT = 2
LAPTOP = re.compile(r"\blap[ -]?tops?\b", re.I)
ACCESSORY = re.compile(
    r"\b(?:bags?|sleeves?|stands?|chargers?|docks?|cases?|batter(?:y|ies)|"
    r"adapt(?:er|or)s?|backpacks?|covers?|accessories|repairs?)\b", re.I)


def _is_laptop(item):
    name = item or ""
    match = LAPTOP.search(name)
    if not match:
        return False
    # "Laptop bag" and "bag for laptop" are accessories, unlike "laptop with bag".
    primary = re.split(r"\s+(?:with|including|and)\s+|[+,]", name, maxsplit=1, flags=re.I)[0]
    return not ACCESSORY.search(primary)


def _rule(department, item):
    if _is_laptop(item):
        return "laptop", LAPTOP_LIMIT, _is_laptop
    # Preserve explicit limits on other inventory, if configured.
    for key, value in json.loads(os.getenv("DEPARTMENT_ITEM_LIMITS") or "{}").items():
        dept, _, needle = key.casefold().partition(":")
        if (dept == (department or "").casefold() and needle and needle != "laptop"
                and needle in (item or "").casefold()):
            return needle, int(value), lambda name: needle in (name or "").casefold()
    return None


def status(session, department, item, exclude_id=None):
    rule = _rule(department, item)
    if not rule:
        return None
    needle, limit, matches = rule
    query = select(Request.item, Request.quantity).where(
        Request.department.collate("NOCASE") == department,
        Request.intent == "purchase",
        or_(Request.status.in_(RESERVED_STATUSES),
            and_(Request.status == "BLOCKED", Request.block_reason == "tool_failure")))
    if exclude_id is not None:
        query = query.where(Request.id != exclude_id)
    reserved = sum(qty or 0 for name, qty in session.execute(query) if matches(name))
    return {"department": department, "item": needle, "limit": limit,
            "reserved": reserved, "remaining": max(0, limit - reserved),
            "period": PERIOD}


def enforce(session, row):
    info = status(session, row.department, row.item, exclude_id=row.id)
    if info and (row.quantity or 0) > info["remaining"]:
        raise AppError(
            409, "allocation_limit",
            f"Request rejected. {row.department} can request up to {info['limit']} "
            f"{info['item']}s this procurement period. {info['reserved']} reserved or approved, "
            f"{info['remaining']} remaining. You requested {row.quantity}.",
            detail={"allocation": info, "requested": row.quantity})
    return info
