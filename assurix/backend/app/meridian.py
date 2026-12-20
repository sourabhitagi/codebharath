"""Executable parameters for CodeBharat PS2 P01–P10. Markdown remains the policy text."""
from datetime import timedelta

PARAMETERS = {
    "P-01": {"approval_bands": [
        {"max_inclusive": 25000, "roles": ["Line Manager"]},
        {"max_inclusive": 100000, "roles": ["Department Head"]},
        {"max_inclusive": 500000, "roles": ["Department Head", "Finance Head"]},
        {"max_inclusive": None, "roles": ["Department Head", "Finance Head", "Director"]}]},
    "P-02": {"bands": [{"max_inclusive": 50000, "required": 0},
                       {"max_inclusive": 200000, "required": 2},
                       {"max_inclusive": None, "required": 3}]},
    "P-03": {"vendor_actions": {"approved": "continue", "blacklisted": "block_notify_procurement",
                                "pending_onboarding": "pause_for_onboarding"}},
    "P-04": {"budget_exception_role": "Finance Head"},
    "P-05": {"window_days": 7, "active_statuses": ["SUBMITTED", "IN_PROGRESS",
             "WAITING_APPROVAL", "APPROVED", "EXECUTING", "COMPLETED"]},
    "P-06": {"urgent_reason_required": True, "working_days": 2, "urgent_working_days": 1},
    "P-07": {"leave_dates_inclusive": True},
    "P-08": {"self_approval_allowed": False},
    "P-09": {"human_approval_required": True},
    "P-10": {"append_only": True},
}


def working_day(utc_time, days):
    """Advance at the same local time on Mon–Fri. No holiday calendar is supplied."""
    offset = timedelta(hours=5, minutes=30)
    local = utc_time + offset
    while days:
        local += timedelta(days=1)
        if local.weekday() < 5:
            days -= 1
    return local - offset
