"""Read-only reference lists for frontend selectors and policy inspection."""
from fastapi import APIRouter, Request
from sqlalchemy import select

from .. import db
from ..models import Department, Policy, User, Vendor

router = APIRouter(tags=["Reference data"])


def records(request, model, key):
    with db.read_only(request.app.state.bind) as session:
        return [dict(row) for row in session.execute(select(model.__table__).order_by(key)).mappings()]


@router.get("/users")
def users(request: Request):
    return records(request, User, User.id)


@router.get("/vendors")
def vendors(request: Request):
    return records(request, Vendor, Vendor.id)


@router.get("/departments")
def departments(request: Request):
    return records(request, Department, Department.id)


@router.get("/policies")
def policies(request: Request):
    return records(request, Policy, Policy.code)