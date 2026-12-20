"""Read-only historical process metrics and separate live timing observations."""
from collections import Counter, defaultdict
from math import fsum
from statistics import median

from sqlalchemy import select

from ..models import AuditLog, HistoricalCase, PastCase, Request, WorkflowStep, now


def _median(values):
    return round(median(values), 6) if values else None


def _share(n, d):
    return round(n / d, 6) if d else None


def _hours(start, end):
    return (end - start).total_seconds() / 3600


def _summary(name, rows):
    waits = [r.wait_hours for r in rows if r.wait_hours is not None]
    work = [r.work_hours for r in rows if r.work_hours is not None]
    sla = [r for r in rows if r.sla_hours is not None and r.wait_hours is not None]
    breaches = sum(r.wait_hours + (r.work_hours or 0) > r.sla_hours for r in sla)
    over = sum(w > 48 for w in waits)
    return dict(step=name, external=name.casefold() == "delivery",
                case_count=len({r.case_id for r in rows}), step_count=len(rows),
                median_wait_hours=_median(waits), median_work_hours=_median(work),
                median_work_minutes=_median([h * 60 for h in work]),
                sla_eligible=len(sla), sla_breaches=breaches,
                sla_breach_rate=_share(breaches, len(sla)), over_48h_count=over,
                over_48h_share=_share(over, len(waits)))


def _live(session, at):
    groups = defaultdict(list)
    waiting = []
    for step, status in session.execute(select(WorkflowStep, Request.status).join(Request)
                                       .where(WorkflowStep.status != "SUPERSEDED")
                                       .order_by(WorkflowStep.id)):
        label = step.owner_role + " approval" if step.key.startswith("approval_") and step.owner_role else step.key
        group = groups[label]
        if step.ready_at and step.completed_at:
            group.append(_hours(step.ready_at, step.completed_at))
        if status == "WAITING_APPROVAL" and step.status == "WAITING_APPROVAL":
            waiting.append(dict(request_id=step.request_id, step_id=step.id,
                                owner_id=step.owner_user_id, role=step.owner_role,
                                elapsed_hours=round(max(0, _hours(step.ready_at, at)), 3) if step.ready_at else None,
                                sla_due=step.sla_due.isoformat() + "Z" if step.sla_due else None,
                                overdue=bool(step.sla_due and step.sla_due < at)))
    counts = Counter(session.scalars(select(AuditLog.action).where(
        AuditLog.action.in_(["reminder_sent", "approval_rerouted", "escalation_unresolved"]))))
    return dict(as_of=at.isoformat() + "Z", waiting_approvals=waiting,
                overdue_count=sum(x["overdue"] for x in waiting),
                reminders_sent=counts["reminder_sent"], escalations=counts["approval_rerouted"],
                unresolved_events=counts["escalation_unresolved"],
                steps=[dict(step=k, completed_count=len(v), median_elapsed_hours=_median(v))
                       for k, v in sorted(groups.items())])


def bottlenecks(session):
    cases = session.execute(select(HistoricalCase.created_at, HistoricalCase.completed_at)).all()
    rows = session.execute(select(PastCase.case_id, PastCase.step, PastCase.wait_hours,
                                  PastCase.work_hours, PastCase.sla_hours)).all()
    groups = defaultdict(list)
    for row in rows:
        groups[row.step].append(row)
    steps = [_summary(k, v) for k, v in groups.items()]
    steps.sort(key=lambda r: (r["median_wait_hours"] is None, -(r["median_wait_hours"] or 0), r["step"]))
    internal = next((r for r in steps if not r["external"] and r["median_wait_hours"] is not None), None)
    wait = fsum(r.wait_hours for r in rows if r.wait_hours is not None)
    work = fsum(r.work_hours for r in rows if r.work_hours is not None)
    return {
        "synthetic": True,
        "global": dict(case_count=len(cases), step_count=len(rows), wait_share=_share(wait, wait + work),
                       median_case_days=_median([_hours(a, b) / 24 for a, b in cases])),
        "steps": steps,
        "biggest_internal_bottleneck": internal,
        "suggestions": [
            "Prepare quotes and check the budget before Finance receives the request.",
            "Keep approvals sequential. Remind the current owner on the second working day.",
            "Name a Finance delegate with an active grant for peak periods.",
        ],
        "live": _live(session, now()),
    }