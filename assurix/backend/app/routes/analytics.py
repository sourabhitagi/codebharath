from fastapi import APIRouter, Request

from .. import db
from ..services.analytics import bottlenecks

router = APIRouter(tags=["Analytics"])


@router.get("/analytics/bottlenecks", summary="Historical bottlenecks and separate live approval timings")
def report(request: Request):
    """Shares and rates are fractions from 0 to 1. Missing SLA rates are null.
    Live elapsed time includes waiting and work. Historical records are synthetic.
    """
    with db.read_only(request.app.state.bind) as session:
        return bottlenecks(session)