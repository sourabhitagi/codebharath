"""Disposable HTTP demonstration. No development requests or mock-tool logs are changed."""
from datetime import datetime, timedelta

import httpx

from run_r001 import isolated, require


def drive(url):
    with httpx.Client(base_url=url, timeout=20, trust_env=False) as client:
        def report():
            return client.get("/analytics/bottlenecks").raise_for_status().json()

        def scan(at):
            return client.post("/system/escalation-scan", params={"now": at.isoformat() + "Z"}).raise_for_status().json()

        initial = report()
        metrics = initial["global"]
        print("Synthetic history:", metrics["case_count"], "cases,", metrics["step_count"], "steps")
        print(f"Waiting: {metrics['wait_share']:.2%}, median case: {metrics['median_case_days']:.2f} days")
        for s in initial["steps"]:
            print(f"{s['step']:27} {s['median_wait_hours']:6.2f}h wait, {s['median_work_minutes']:5.1f} min work")
        print("Largest internal delay:", initial["biggest_internal_bottleneck"]["step"])
        result = client.post("/requests", json={"source_id": "R001", "vendor": "V01",
                            "item": "replacement laptop", "quantity": 1, "estimated_cost": 70000}
                             ).raise_for_status().json()
        for step in result["steps"][:2]:
            data = {"quotes_received": 2} if step["key"] == "quote_collection" else {}
            result = client.post(f"/steps/{step['id']}/complete", json={
                "actor_id": step["owner_user_id"], "data": data}).raise_for_status().json()
        approval = result["steps"][2]
        start = datetime.fromisoformat(approval["ready_at"])
        late = datetime.fromisoformat(approval["sla_due"]) + timedelta(seconds=1)
        reminder = scan(start + timedelta(hours=24))
        escalation = scan(late)
        replay = scan(late)
        require(reminder["reminders_sent"] == 1 and escalation["escalations"] == 1,
                "Reminder or reassignment missing")
        require(not replay["escalations"] and not replay["reminders_sent"], "Duplicate scan")
        reroute = escalation["rerouted"][0]
        current = client.get("/requests/R001").raise_for_status().json()
        require(current["status"] == "WAITING_APPROVAL" and not current["approvals"], "Unexpected decision")
        require(initial["global"] == report()["global"], "Historical metrics changed")
        print("PASS reminder and escalation:", reroute["previous_owner_id"], "->", reroute["owner_id"],
              reroute["reason"], current["status"], "zero approvals")


def receipts(calls):
    require([(c["tool"], c["payload"]["purpose"]) for c in calls] ==
            [("notify", "reminder"), ("notify", "escalation")], "Unexpected mock calls")
    print("PASS two simulated notifications, no email or purchase order")


if __name__ == "__main__":
    isolated(drive, receipts)