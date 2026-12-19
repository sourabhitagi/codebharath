"""Local synthetic tools only. Persist a receipt before allowing the next call."""
from urllib.parse import urlsplit

import httpx
from sqlalchemy import select

from . import config
from .models import ToolCall
from .services import audit


def send(tool, payload):
    base = urlsplit(config.TOOLS_BASE_URL)
    if base.scheme != "http" or base.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Only a local mock tools server is allowed")
    response = httpx.post(f"{config.TOOLS_BASE_URL}/{tool}", json=payload,
                          timeout=config.TOOLS_TIMEOUT_SECONDS, trust_env=False)
    response.raise_for_status()
    return response.json()


def call(session, row, tool, payload):
    purpose = payload.get("purpose", "workflow_execution")
    # Keep SLA notifications distinct from the single post-approval notify receipt.
    sla_message = tool == "notify" and purpose in {"reminder", "escalation"}
    ledger_key = f"notify:{payload['idempotency_key']}" if sla_message else tool
    existing = session.scalar(select(ToolCall).where(
        ToolCall.request_id == row.id, ToolCall.tool == ledger_key, ToolCall.status == "success"))
    if existing:
        return existing
    key = payload["idempotency_key"]
    receipt = ToolCall(request_id=row.id, tool=ledger_key, idempotency_key=key,
                       payload_summary=payload, status="failed")
    try:
        result = send(tool, payload)
        identifier = "po_id" if tool == "po" else "message_id"
        if (not isinstance(result, dict) or result.get("ok") is not True
                or result.get("simulated") is not True or result.get("tool") != tool
                or result.get("request_id") != row.id or result.get("idempotency_key") != key
                or not isinstance(result.get(identifier), str) or not result[identifier].strip()):
            raise ValueError("Invalid mock tool receipt")
        receipt.result = result
        receipt.status = "success"
    except httpx.HTTPStatusError as exc:
        receipt.error = f"Mock {tool} returned HTTP {exc.response.status_code}"
        try:
            detail = exc.response.json().get("detail")
            if isinstance(detail, dict):
                receipt.result = {"error": detail.get("error"), "message": detail.get("message")}
        except (ValueError, AttributeError):
            pass
    except (httpx.HTTPError, ValueError) as exc:
        receipt.error = f"Mock {tool} failed: {type(exc).__name__}"
    session.add(receipt)
    code = {"blocked_vendor_alert": "P-03", "reminder": "P-06", "escalation": "P-06"}.get(purpose, "P-09")
    audit.write(session, row.id, "system", "tool_call", code, {
        "reason": receipt.error or "Mock service confirmed execution", "tool": tool,
        "idempotency_key": key, "status": receipt.status, "result": receipt.result,
        "approved_by": payload.get("approved_by", []), "purpose": payload.get("purpose", "workflow_execution"),
    })
    return receipt