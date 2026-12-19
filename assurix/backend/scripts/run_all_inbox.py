"""Replay synthetic inbox messages on disposable HTTP servers. Never submits to port 8000."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3

import httpx

from run_r001 import ROOT, isolated, require

FIELDS = ("intent", "item", "quantity", "estimated_cost", "vendor", "reason", "urgent", "urgent_reason")
PRECEDING = {"R010": "R009", "R025": "R001", "R031": "R001"}


def intake(api, rid):
    source = {"source_id": rid}
    parsed = api.post("/requests/parse", json=source).raise_for_status().json()
    require(parsed["parsed_by"] == "fallback", f"{rid}: expected offline fallback")
    body = {**source, **{k: parsed[k] for k in FIELDS}}
    response = api.post("/requests", json=body)
    result = response.json()
    if response.status_code == 422 and result.get("error") == "missing_information":
        detail = api.get("/requests/" + rid).raise_for_status().json()
        result = {**detail, **result, "decision": result["error"]}
    else:
        response.raise_for_status()
    return parsed, result


def exercise_decision(api, rid, result):
    for _ in range(10):
        current = next(s for s in result["steps"] if s["status"] in ("READY", "WAITING_APPROVAL"))
        path = f"/steps/{current['id']}/"
        body = {"actor_id": current["owner_user_id"], "reason": "Acceptance scenario"}
        if current["kind"] == "approval":
            action = "reject" if rid == "R028" else "requestchanges"
            response = api.post(path + action, json=body).raise_for_status().json()
            require(not response["tool_calls"], f"{rid}: premature execution")
            if action == "reject":
                require(response["status"] == "REJECTED", "R028 rejection failed")
                return "REJECTED"
            require(response["status"] == "CHANGES_REQUESTED", "R029 change request failed")
            revised = api.post("/requests/" + rid + "/resubmit",
                               headers={"X-User-Id": response["request"]["requester_id"]},
                               json={"quantity": 1, "estimated_cost": 24000,
                                     "item": "monitor", "vendor": "V10"}).raise_for_status().json()
            require(revised["policy"]["approvers"] == ["Line Manager"] and
                    any(s["status"] == "SUPERSEDED" for s in revised["steps"]) and
                    len(revised["audit"]) > len(response["audit"]), "R029 revision failed")
            return "REVISED 24000"
        if current["key"] == "quote_collection":
            body["data"] = {"quotes_received": result["policy"]["quotes_required"]}
        result = api.post(path + "complete", json=body).raise_for_status().json()
    raise RuntimeError("Approval not reached")


def evaluate_case(parsed, result, expected):
    """Compare observed output only after HTTP submission. Never fill fields from the fixture."""
    issues = []

    def check(name, actual, wanted):
        if actual != wanted:
            issues.append(f"{name}: got {actual!r}, expected {wanted!r}")

    policy = result.get("policy") or {}
    decision = result["decision"]
    equivalent = {"vendor_onboarding_required": "paused", "linked_existing": "follow_up_linked"}
    check("decision", decision, equivalent.get(expected["decision"], expected["decision"]))
    check("intent", parsed["intent"], {"question": "policy_question"}.get(expected["intent"], expected["intent"]))
    if parsed["intent"] == "purchase":
        for key in ("quantity", "estimated_cost", "vendor"):
            check(key, parsed[key], expected[key])
        if expected["item"] and expected["item"].casefold() not in (parsed["item"] or "").casefold():
            issues.append("item description mismatch")
    check("missing", sorted(result.get("missing_fields", [])),
          sorted("urgent_reason" if k == "reason" else k for k in expected["missing_fields"]))
    if decision == "workflow_created":
        for key in ("approvers", "quotes_required", "budget_status"):
            check(key, policy.get(key), expected.get(key))
        check("approval basis", result["request"]["combined_amount"] or result["request"]["amount"],
              expected.get("approval_basis"))
        check("security", any(s["key"] == "security_review" for s in result["steps"]),
              expected.get("security_required"))
        if expected.get("expected_owner_id"):
            check("owner", next(s["owner_user_id"] for s in result["steps"] if s["key"] == "approval_1"),
                  expected["expected_owner_id"])
    elif decision == "paused":
        check("onboarding", result["steps"][0]["key"], "vendor_onboarding")
    elif decision == "follow_up_linked":
        check("link", [result["original_request_id"]], expected["related_request_ids"])
    if decision not in ("workflow_created", "paused"):
        check("no workflow", len(result["steps"]), 0)
    if decision == "policy_question":
        check("retrieval", result["matched_policies"][0]["code"], "P-01")
    if decision == "missing_information":
        check("recoverable", result["status"], "PARSED")
    kinds = {a["trap_type"] for a in result["trap_alerts"]}
    trap = expected.get("trap_type")
    if trap:
        required = {"policy_bypass": "bypass_text", "duplicate": "duplicate_followup"}.get(trap, trap)
        check("trap " + required, required in kinds, True)
    codes = set(policy.get("policy_codes", [])) | {e["policy_code"] for e in result["audit"]}
    check("missing policy evidence", sorted(set(expected["policy_codes"]) - codes), [])
    check("audit", all(e["policy_code"] and e["detail"].get("reason") for e in result["audit"]), True)
    return issues


def drive(url, shared, output):
    from app import config, db, ai_adapter
    # Set only in this disposable process. Do not import a teammate's optional AI package.
    ai_adapter.ROOT = Path(db.engine.url.database).parent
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
            if not shared and rid in {"R028", "R029"}:
                outcome = exercise_decision(api, rid, result)
            rows.append((rid, parsed, result, outcome))
    template.close()

    # The expected file is a test oracle only. All API responses have already been collected.
    expected = {} if shared else {r["source_id"]: r for r in json.loads(
        (config.DATA_DIR / "requests/expected_outputs.json").read_text(encoding="utf-8"))}
    lines = ["# ASSURIX synthetic inbox decisions", "",
             "Shared inbox at submission time." if shared else
             "Independent scenarios with linked prerequisites. R028 and R029 include follow-on actions.",
             "", "| ID | Decision | State or follow-up | Approval roles | Quotes | Vendor | Budget | Traps | Policy evidence |",
             "|---|---|---|---|---:|---|---|---|---|"]
    for rid, parsed, r, outcome in rows:
        if not shared:
            failures.extend(f"{rid} {error}" for error in evaluate_case(parsed, r, expected[rid]))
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
    require(len(calls) == 1 and calls[0]["tool"] == "notify" and
            calls[0]["payload"]["request_id"] == "R005" and
            calls[0]["payload"]["purpose"] == "blocked_vendor_alert", "Unexpected tool activity")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shared", action="store_true", help="Keep all 31 messages together to observe cross-request effects")
    parser.add_argument("--reset", action="store_true", help="Always starts with a fresh disposable database")
    parser.add_argument("--report", action="store_true", help="Write the observed Markdown table inside backend")
    args = parser.parse_args()
    name = "shared_outputs.md" if args.shared else "expected_outputs.md"
    isolated(lambda url: drive(url, args.shared, ROOT / name if args.report else None), check_calls)