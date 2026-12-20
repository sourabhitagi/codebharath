from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Intent = Literal["purchase", "policy_question", "follow_up", "vendor_onboarding"]


class SandboxInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True,
                              json_schema_extra={"examples": [{
                                  "amount": 620000, "vendor": "TechNova Systems",
                                  "quote_count": 2, "department": "Engineering",
                                  "approver_on_leave": False,
                              }]})
    amount: int = Field(gt=0, le=2**53 - 1, description="Total purchase amount in whole INR")
    vendor: str = Field(min_length=1, description="Vendor ID or name")
    quote_count: int = Field(default=0, ge=0, le=2**63 - 1)
    department: str = Field(min_length=1, description="Department ID or name")
    approver_on_leave: bool = Field(default=False, description="Simulate leave for the first approver")


class ParseBody(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True,
                              json_schema_extra={"examples": [{"source_id": "R001"}]})
    source_id: str | None = Field(None, min_length=1)
    raw_text: str | None = Field(None, min_length=1, max_length=20000)

    @model_validator(mode="after")
    def one_source(self):
        if bool(self.source_id) == bool(self.raw_text):
            raise ValueError("Provide either source_id or raw_text")
        return self


class ConfirmBody(ParseBody):
    model_config = ConfigDict(strict=True, json_schema_extra={"examples": [{
        "source_id": "R001", "intent": "purchase", "item": "replacement laptop",
        "quantity": 1, "estimated_cost": 70000, "vendor": "TechNova Systems"
    }]})
    intent: Intent = "purchase"
    item: str | None = None
    quantity: int | None = Field(None, le=2**63 - 1)
    estimated_cost: int | None = Field(None, le=2**53 - 1)
    amount: int | None = Field(None, le=2**53 - 1)
    vendor: str | None = None
    reason: str | None = None
    urgent: bool = False
    urgent_reason: str | None = None
    item_category: str | None = None

    @model_validator(mode="after")
    def reconcile_amount(self):
        if self.amount is not None:
            if self.estimated_cost is not None and self.amount != self.estimated_cost:
                raise ValueError("Conflicting amounts")
            self.estimated_cost = self.amount
        return self


class ParsedFields(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", str_strip_whitespace=True)
    intent: Intent
    item: str | None
    quantity: int | None = Field(ge=1)
    estimated_cost: int | None = Field(ge=0)
    vendor: str | None
    reason: str | None = None
    urgent: bool = False
    urgent_reason: str | None = None
    quotes_mentioned: int | None = Field(None, ge=0)


def missing_fields(fields):
    if fields.intent == "vendor_onboarding":
        return [] if fields.vendor else ["vendor"]
    if fields.intent != "purchase":
        return []
    missing = []
    if not fields.estimated_cost or fields.estimated_cost < 1:
        missing.append("estimated_cost")
    if not fields.vendor:
        missing.append("vendor")
    if not fields.item:
        missing.append("item")
    if not fields.quantity or fields.quantity < 1:
        missing.append("quantity")
    if fields.urgent and not fields.urgent_reason:
        missing.append("urgent_reason")
    return missing