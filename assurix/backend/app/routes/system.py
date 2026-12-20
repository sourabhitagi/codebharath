from datetime import datetime, timezone

from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from ..errors import AppError
from ..models import now as utc_now
from ..services import audit, escalation

router = APIRouter(tags=["System"])


@router.post("/system/escalation-scan", summary="Check pending human approvals and send SLA notices")
def escalation_scan(request: Request, now: str | None = None):
    """Runs once and changes live assignments. An optional ISO timestamp simulates the scan clock.
    Naive times are UTC. Never grants approval. Check failed_notifications for delivery failures.
    """
    try:
        at = datetime.fromisoformat(now.replace("Z", "+00:00")) if now is not None else utc_now()
        if at.tzinfo:
            at = at.astimezone(timezone.utc).replace(tzinfo=None)
        if at.year >= 9999:
            raise ValueError
    except (ValueError, OverflowError):
        raise AppError(422, "validation_error", "Provide a valid ISO-8601 scan time",
                       detail={"fields": [{"field": ["query", "now"], "message": "Invalid date"}]})
    with Session(request.app.state.bind) as session, audit.transaction(session):
        return escalation.scan(session, at)

@router.post("/system/reset-demo", summary="Reset the demo database to the seeded state")
def reset_demo(request: Request):
    from ..seed import reset, seed
    reset(request.app.state.bind)
    return {"status": "reset", **seed(request.app.state.bind)}
