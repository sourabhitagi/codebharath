from datetime import datetime, timezone

from sqlalchemy import (
    JSON, Boolean, Column, Date, DateTime, Float, ForeignKey, Index, Integer,
    Numeric, String, Text, text, CheckConstraint, Computed, UniqueConstraint,
)

from .db import Base


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def timestamp():
    return Column(DateTime, default=now, nullable=False)


def user_ref(required=False):
    return Column(String, ForeignKey("users.id"), index=True, nullable=not required)


def request_ref():
    return Column(String, ForeignKey("requests.id"), nullable=False, index=True)


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String)
    role = Column(String, nullable=False)
    department = Column(String)
    department_id = Column(String, ForeignKey("departments.id"), index=True)
    manager_id = user_ref()
    leave_start = Column(Date)
    leave_end = Column(Date)
    delegate_id = user_ref()


class Department(Base):
    __tablename__ = "departments"
    id = Column(String, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    budget_total = Column(Numeric(18, 2))
    budget_remaining = Column(Numeric(18, 2))
    head_id = user_ref()


class Vendor(Base):
    __tablename__ = "vendors"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    note = Column(Text)
    category = Column(String)
    status = Column(String, nullable=False)


class Policy(Base):
    __tablename__ = "policies"
    code = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    rule_text = Column(Text, nullable=False)
    structured_rule = Column(JSON)


class Request(Base):
    __tablename__ = "requests"
    __table_args__ = (Index("ix_split", "department", "vendor_id", "created_at"),)
    id = Column(String, primary_key=True)
    source_id = Column(String, unique=True)
    requester_id = user_ref(True)
    department = Column(String, nullable=False)
    department_id = Column(String, ForeignKey("departments.id"), index=True)
    subject = Column(Text)
    source_created_at = Column(String)
    raw_text = Column(Text, nullable=False)
    request_date = Column(Date, nullable=False)
    intent = Column(String)
    item = Column(String)
    quantity = Column(Integer)
    amount = Column(Numeric(18, 2))
    vendor_id = Column(String, ForeignKey("vendors.id"), index=True)
    vendor_name = Column(String)
    reason = Column(Text)
    urgent = Column(Boolean, default=False)
    urgent_reason = Column(Text)
    quotes_received = Column(Integer, default=0, nullable=False)
    status = Column(String, default="SUBMITTED", nullable=False)
    block_reason = Column(Text)
    parsed_json = Column(JSON)
    confirmed_json = Column(JSON)
    policy_result_json = Column(JSON)
    linked_request_ids = Column(JSON, default=list)
    combined_amount = Column(Numeric(18, 2))
    created_at = timestamp()
    updated_at = Column(DateTime, default=now, onupdate=now, nullable=False)


class WorkflowStep(Base):
    __tablename__ = "workflow_steps"
    id = Column(Integer, primary_key=True)
    request_id = request_ref()
    sequence = Column(Integer, nullable=False)
    key = Column(String, nullable=False)
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    owner_role = Column(String)
    owner_user_id = user_ref()
    original_owner_id = user_ref()
    status = Column(String, default="PENDING", nullable=False)
    depends_on = Column(JSON, default=list)
    sla_due = Column(DateTime)
    policy_code = Column(String)
    data = Column(JSON, default=dict)
    created_at = timestamp()
    ready_at = Column(DateTime)
    completed_at = Column(DateTime)


class Approval(Base):
    __tablename__ = "approvals"
    id = Column(Integer, primary_key=True)
    step_id = Column(Integer, ForeignKey("workflow_steps.id"), index=True, unique=True, nullable=False)
    approver_id = user_ref(True)
    decision = Column(String, nullable=False)
    reason = Column(Text)
    decided_at = timestamp()


class TrapAlert(Base):
    __tablename__ = "trap_alerts"
    id = Column(Integer, primary_key=True)
    request_id = request_ref()
    trap_type = Column(String, nullable=False)
    policy_code = Column(String)
    severity = Column(String)
    evidence = Column(JSON)
    action = Column(String)
    related_request_ids = Column(JSON, default=list)
    combined_amount = Column(Numeric(18, 2))
    explanation = Column(Text)
    created_at = timestamp()


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    request_id = request_ref()
    actor = Column(String, nullable=False)
    action = Column(String, nullable=False)
    policy_code = Column(String)
    detail = Column(JSON)
    created_at = timestamp()


class ToolCall(Base):
    __tablename__ = "tool_calls"
    __table_args__ = (
        Index("uq_tool_success", "request_id", "tool", unique=True,
              sqlite_where=text("status = 'success'")),
    )
    id = Column(Integer, primary_key=True)
    request_id = request_ref()
    tool = Column(String, nullable=False)
    idempotency_key = Column(String)
    payload_summary = Column(JSON)
    status = Column(String, nullable=False)
    result = Column(JSON)
    error = Column(Text)
    created_at = timestamp()


class Budget(Base):
    """Opening balance. Departments retain the editable live balance."""
    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("budget_total - budget_spent = budget_remaining"),
        CheckConstraint("budget_spent >= 0 AND budget_remaining >= 0"),
    )
    department_id = Column(String, ForeignKey("departments.id"), primary_key=True)
    currency = Column(String, nullable=False)
    budget_total = Column(Integer, nullable=False)
    budget_spent = Column(Integer, nullable=False)
    budget_remaining = Column(Integer, nullable=False)
    as_of = Column(Date, nullable=False)


class Delegation(Base):
    __tablename__ = "delegations"
    __table_args__ = (CheckConstraint("valid_from <= valid_to AND approver_id <> delegate_id"),)
    approver_id = Column(String, ForeignKey("users.id"), primary_key=True)
    delegate_id = Column(String, ForeignKey("users.id"), primary_key=True, index=True)
    valid_from = Column(Date, primary_key=True)
    valid_to = Column(Date, primary_key=True)
    scope = Column(String, primary_key=True)


class HistoricalCase(Base):
    __tablename__ = "historical_cases"
    case_id = Column(String, primary_key=True)
    requester_id = user_ref()
    department_id = Column(String, ForeignKey("departments.id"), index=True)
    vendor_id = Column(String, ForeignKey("vendors.id"), index=True)
    amount = Column(Integer, nullable=False)
    currency = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=False)
    outcome = Column(String, nullable=False)


class PastCase(Base):
    __tablename__ = "past_cases"
    __table_args__ = (
        UniqueConstraint("case_id", "sequence"),
        CheckConstraint("sequence > 0 AND ready_at <= started_at AND started_at <= completed_at"),
    )
    id = Column(Integer, primary_key=True)
    case_id = Column(String, ForeignKey("historical_cases.case_id"), index=True, nullable=False)
    sequence = Column(Integer, nullable=False)
    owner_role = Column(String, nullable=False)
    source_department = Column(String)
    owner_id = Column(String)
    owner_user_id = Column(String, Computed("NULLIF(owner_id, 'SYSTEM')"),
                           ForeignKey("users.id"), index=True)
    ready_at = Column(DateTime, nullable=False)
    started_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=False)
    sla_hours = Column(Float)
    step = Column(String, nullable=False)
    wait_hours = Column(Float)
    work_hours = Column(Float)
    outcome = Column(String)