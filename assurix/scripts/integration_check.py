"""End-to-end integration check against a running backend + mock tools.

Start mock tools (:9000) and backend (:8000) on a freshly seeded DB first,
then:  backend/.venv/bin/python scripts/integration_check.py
Exercises the same payloads the frontend adapter sends.
"""
import sys
import httpx

BASE = "http://127.0.0.1:8000"
c = httpx.Client(base_url=BASE, timeout=10, trust_env=False)
failures = []

def check(name, cond, extra=""):
    print(("PASS" if cond else "FAIL"), name, extra)
    if not cond:
        failures.append(name)

def detail(rid):
    return c.get(f"/requests/{rid}").json()

def act_ready(rid, key=None):
    """Complete/approve the currently actionable step(s) as their owners."""
    for _ in range(12):
        d = detail(rid)
        step = next((s for s in d["steps"] if s["status"] in ("READY", "WAITING_APPROVAL")
                     and s["owner_user_id"] and (key is None or s["key"] == key)), None)
        if not step:
            return d
        if step["status"] == "WAITING_APPROVAL":
            r = c.post(f"/steps/{step['id']}/approve",
                       json={"actor_id": step["owner_user_id"], "reason": "Integration check"})
        else:
            data = {}
            if step["key"] == "quote_collection":
                data = {"quotes_received": max(1, d["policy"]["quotes_required"] - d["request"]["quotes_received"])}
            elif step["key"] == "security_review":
                data = {"outcome": "pass"}
            elif step["key"] == "vendor_onboarding":
                data = {"outcome": "approved"}
            r = c.post(f"/steps/{step['id']}/complete",
                       json={"actor_id": step["owner_user_id"], "data": data})
        check(f"{rid} {step['key']} by {step['owner_user_id']}", r.status_code == 200, str(r.status_code))
        if key:
            return detail(rid)
    return detail(rid)

check("health", c.get("/health").json().get("policy_count") == 10)
# R001 full journey: parse (AI) -> confirm -> quotes -> budget -> approve -> PO -> delivery
p = c.post("/requests/parse", json={"source_id": "R001"}).json()
check("R001 parse", p["intent"] == "purchase" and p["estimated_cost"] == 70000 and p["vendor"] == "TechNova Systems", str(p.get("parsed_by")))
r = c.post("/requests", json={"source_id": "R001", "intent": "purchase", "item": p["item"],
           "quantity": p["quantity"], "estimated_cost": p["estimated_cost"], "vendor": p["vendor"]})
check("R001 create", r.status_code == 200 and r.json()["decision"] == "workflow_created")
d = act_ready("R001")
check("R001 completed", d["status"] == "COMPLETED", d["status"])
check("R001 tools notify/email/po", [t["tool"] for t in d["tool_calls"]] == ["notify", "email", "po"])
check("R001 audit recorded", len(d["audit"]) > 10, str(len(d["audit"])))
# R031 follow-up links to R001, no duplicate workflow
c.post("/requests/parse", json={"source_id": "R031"})
r = c.post("/requests", json={"source_id": "R031", "intent": "follow_up", "item": "replacement laptop",
           "quantity": 1, "estimated_cost": 70000, "vendor": "TechNova Systems"})
check("R031 follow-up linked", r.json().get("decision") == "follow_up_linked", str(r.json().get("decision")))
# R005 blacklisted vendor blocked, no PO
c.post("/requests/parse", json={"source_id": "R005"})
r = c.post("/requests", json={"source_id": "R005", "intent": "purchase", "item": "laptop",
           "quantity": 1, "estimated_cost": 70000, "vendor": "Apex IT Traders"})
d = detail("R005")
check("R005 blocked", d["status"] == "BLOCKED" and not any(t["tool"] == "po" for t in d["tool_calls"]), d["status"])
check("R005 trap alert", any(t["policy_code"] == "P-03" for t in d["trap_alerts"]))
# R009 + R010 split purchase aggregates (P-05)
for rid in ("R009", "R010"):
    c.post("/requests/parse", json={"source_id": rid})
    c.post("/requests", json={"source_id": rid, "intent": "purchase", "item": "desks",
           "quantity": 1, "estimated_cost": 22000, "vendor": "Karnataka Furniture Works"})
d = detail("R010")
check("R010 split trap", any(t["policy_code"] == "P-05" for t in d["trap_alerts"]),
      str([t["trap_type"] for t in d["trap_alerts"]]))
# R011 sensitive software: security review before approval
c.post("/requests/parse", json={"source_id": "R011"})
c.post("/requests", json={"source_id": "R011", "intent": "purchase", "item": "sensitive software license",
       "quantity": 1, "estimated_cost": 90000, "vendor": "DataSafe Analytics"})
d = detail("R011")
check("R011 security review step", any(s["key"] == "security_review" for s in d["steps"]))
d = act_ready("R011")
check("R011 completed", d["status"] == "COMPLETED", d["status"])
# R014 policy question: answered, no workflow
c.post("/requests/parse", json={"source_id": "R014"})
r = c.post("/requests", json={"source_id": "R014", "intent": "policy_question"})
check("R014 policy answer", r.json().get("decision") == "policy_question" and bool(r.json().get("answer")))
# R015 missing amount: asks, never guesses
p = c.post("/requests/parse", json={"source_id": "R015"}).json()
check("R015 missing amount flagged", "estimated_cost" in p["missing_fields"], str(p["missing_fields"]))
# Sandbox tiers + zero writes
before = len(c.get("/requests").json())
chains = {}
for amount in (24000, 70000, 210000, 620000):
    s = c.post("/sandbox/evaluate", json={"amount": amount, "vendor": "TechNova Systems",
               "department": "Engineering", "quote_count": 3, "approver_on_leave": False}).json()
    chains[amount] = s["approvers"]
check("sandbox chains grow", [len(chains[a]) for a in sorted(chains)] == [1, 1, 2, 3], str(chains))
check("sandbox zero writes", len(c.get("/requests").json()) == before)
# Analytics bottleneck
a = c.get("/analytics/bottlenecks").json()
check("analytics finance bottleneck", a["biggest_internal_bottleneck"]["step"] == "finance_approval",
      str(a.get("biggest_internal_bottleneck")))

# --- Simple-demo scenarios (manual submit, same payloads as /demo page) ---
def manual(employee, item, amount, vendor, reason="Demo"):
    r = c.post("/requests", headers={"X-User-Id": employee}, json={
        "raw_text": f"Please purchase 1 {item} for ₹{amount} from {vendor}. Reason: {reason}.",
        "intent": "purchase", "item": item, "quantity": 1,
        "estimated_cost": amount, "vendor": vendor, "reason": reason})
    check(f"manual submit {item}", r.status_code == 200, str(r.status_code))
    return r.json()

def prepare(d):
    for _ in range(6):
        step = next((s for s in d["steps"] if s["status"] == "READY" and s["owner_user_id"] and s["kind"] != "approval"), None)
        if not step:
            return d
        data = {}
        if step["key"] == "quote_collection":
            data = {"quotes_received": max(1, d["policy"]["quotes_required"] - d["request"]["quotes_received"])}
        elif step["key"] == "security_review":
            data = {"outcome": "pass"}
        elif step["key"] == "vendor_onboarding":
            data = {"outcome": "approved"}
        d = c.post(f"/steps/{step['id']}/complete", json={"actor_id": step["owner_user_id"], "data": data}).json()
    return d

# Duplicate approval prevention (backend, not button disabling)
d = prepare(manual("E01", "monitor", 25000, "Sahyadri Office Supplies"))
step = next(s for s in d["steps"] if s["status"] == "WAITING_APPROVAL")
r1 = c.post(f"/steps/{step['id']}/approve", json={"actor_id": step["owner_user_id"], "reason": "Approved after verification"})
r2 = c.post(f"/steps/{step['id']}/approve", json={"actor_id": step["owner_user_id"], "reason": "Approved after verification"})
check("duplicate approval idempotent", r2.json().get("idempotent_replay") is True)
r3 = c.post(f"/steps/{step['id']}/approve", json={"actor_id": step["owner_user_id"], "reason": "Different decision"})
check("changed duplicate decision conflicts", r3.status_code == 409, str(r3.status_code))
# Budget violation routes to Finance exception, cannot bypass
d = manual("E09", "server", 620000, "TechNova Systems")
check("budget violation flagged", d["policy"]["budget_status"] == "exception_required", str(d["policy"]["budget_status"]))
d = prepare(d)
keys = [s["key"] for s in d["steps"]]
check("budget exception step exists", "budget_exception_approval" in keys, str(keys))
# Rejection stops workflow
d = prepare(manual("E15", "executive chair", 40000, "Karnataka Furniture Works"))
step = next(s for s in d["steps"] if s["status"] == "WAITING_APPROVAL")
r = c.post(f"/steps/{step['id']}/reject", json={"actor_id": step["owner_user_id"], "reason": "Not required this quarter"})
check("rejection stops workflow", r.json()["status"] == "REJECTED", r.json()["status"])
# Request more information, then employee resubmits and workflow resumes
d = prepare(manual("E15", "printer", 29000, "TechNova Systems"))
step = next(s for s in d["steps"] if s["status"] == "WAITING_APPROVAL")
r = c.post(f"/steps/{step['id']}/requestchanges", json={"actor_id": step["owner_user_id"], "reason": "Which model and why?"})
check("more information state", r.json()["status"] == "CHANGES_REQUESTED", r.json()["status"])
r = c.post(f"/requests/{d['request_id']}/resubmit", headers={"X-User-Id": "E15"}, json={
    "intent": "purchase", "item": "printer", "quantity": 1, "estimated_cost": 29000,
    "vendor": "TechNova Systems", "reason": "HP LaserJet for team printing, model specified"})
check("resubmit resumes workflow", r.status_code == 200 and r.json()["status"] in ("IN_PROGRESS", "WAITING_APPROVAL"), str(r.json().get("status")))

print("\n%d failures" % len(failures))
sys.exit(1 if failures else 0)
