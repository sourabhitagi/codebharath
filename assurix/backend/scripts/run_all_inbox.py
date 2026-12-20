"""Replay synthetic inbox messages on disposable HTTP servers. Never submits to port 8000."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3

import httpx

from run_r001 import ROOT, isolated, require

FIELDS = ("intent", "item", "quantity", "estimated_cost", "vendor", "reason", "urgent", "urgent_reason")
PRECEDING = {"R010": "R009", "R031": "R001"}


def intake(api, rid):
    source = {"source_id": rid}
    parsed = api.post("/requests/parse", json=source).raise_for_status().json()
    require(parsed["parser_source"] == "fallback", f"{rid}: expected offline fallback")
    body = {**source, **{k: parsed[k] for k in FIELDS}}
    response = api.post("/requests", json=body)
    result = response.json()
    if response.status_code == 422 and result.get("error") == "missing_information":
        detail = api.get("/requests/" + rid).raise_for_status().json()
        result = {**detail, **result, "decision": result["error"]}
    else:
        response.raise_for_status()
    return parsed, result


def evaluate_case(parsed, result, rid):
    """Invariant checks only. The institute supplies no answer file."""
    issues = []
    decision = result["decision"]
    if rid in {"R005", "R028"}:
        require(decision == "blocked" and not result["steps"], f"{rid}: blacklist")
    if rid in {"R004", "R019"}:
        require([s["key"] for s in result["steps"]] == ["vendor_onboarding", "vendor_finance"],
                f"{rid}: independent reviews")
    if rid == "R010":
        require(result["request"]["combined_amount"] == 44000, "Split not detected")
    if rid == "R011":
        require(any(s["key"] == "security_review" for s in result["steps"]), "Data review")
    if rid == "R014":
        require(result["matched_policies"][0]["code"] == "P-01", "Policy retrieval")
    if rid == "R015":
        require("estimated_cost" in parsed["missing_fields"], "Missing price")
    if rid == "R031":
        require(result.get("original_request_id") == "R001", "Follow-up lost")
    require(not result["approvals"], "No automatic approvals")
    require(not any(t["tool"] == "po" for t in result["tool_calls"]), "Premature order")
    if parsed["missing_fields"]:
        require(decision == "missing_information", f"{rid}: incomplete purchase advanced")
    return issues


def drive(url, shared, output):
    from app import config, db, ai_adapter
    ids = sorted(x["id"] for x in json.loads((config.DATA_DIR / "requests/inbox.json").read_text(encoding="utf-8")))
    require(len(ids) == len(set(ids)) == 31, "Expected 31 unique inbox IDs")
    rows, failures = [], []
    template = sqlite3.connect(":memory:")
    with db.engine.connect() as conn:
        conn.connection.driver_connection.backup(template)
    with httpx.Client(base_url=url, timeout=30, trust_env=False) as api:
        for rid in ids:
            if not shared:
                with db.engine.connect() as conn:
                    template.backup(conn.connection.driver_connection)
                if rid in PRECEDING:
                    intake(api, PRECEDING[rid])
            parsed, result = intake(api, rid)
            outcome = result["status"]
            rows.append((rid, parsed, result, outcome))
    template.close()

    lines = ["# ASSURIX synthetic inbox decisions", "",
             "Shared inbox at submission time." if shared else
             "Independent scenarios with linked prerequisites. CodeBharat PS2 kit.",
             "", "| ID | Decision | State or follow-up | Approval roles | Quotes | Vendor | Budget | Traps | Policy evidence |",
             "|---|---|---|---|---:|---|---|---|---|"]
    for rid, parsed, r, outcome in rows:
        failures.extend(f"{rid} {error}" for error in evaluate_case(parsed, r, rid))
        p = r.get("policy") or {}
        codes = p.get("policy_codes") or sorted({a["policy_code"] for a in r["audit"]})
        fields = [rid, r["decision"], outcome, " > ".join(p.get("approvers", [])),
                  str(p.get("quotes_required", "-")), p.get("vendor_status"), p.get("budget_status"),
                  ", ".join(t["trap_type"] for t in r["trap_alerts"]), ", ".join(codes)]
        lines.append("| " + " | ".join(v or "-" for v in fields) + " |")
    print("\n".join(lines))
    print(dict(Counter(r["decision"] for _, _, r, _ in rows)))
    require(not failures, "\n".join(failures))
    if output:
        output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("PASS", len(rows), "shared submissions" if shared else "isolated scenario checks")


def check_calls(calls):
    require(len(calls) == 2 and {x["payload"]["request_id"] for x in calls} == {"R005", "R028"}
            and all(x["tool"] == "notify" and x["payload"]["purpose"] == "blocked_vendor_alert"
                    for x in calls), "Unexpected tool activity")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shared", action="store_true", help="Keep all 31 messages together to observe cross-request effects")
    parser.add_argument("--reset", action="store_true", help="Always starts with a fresh disposable database")
    parser.add_argument("--report", action="store_true", help="Write the observed Markdown table inside backend")
    args = parser.parse_args()
    name = "shared_outputs.md" if args.shared else "expected_outputs.md"
    isolated(lambda url: drive(url, args.shared, ROOT / name if args.report else None), check_calls)