"""Run all six trap scenarios over local HTTP in disposable databases."""
import httpx

from run_r001 import isolated, require


def drive(url):
    with httpx.Client(base_url=url, timeout=20, trust_env=False) as client:
        def submit(rid):
            source = {"source_id": rid}
            parsed = client.post("/requests/parse", json=source).raise_for_status().json()
            body = {k: parsed[k] for k in ("intent", "item", "vendor", "estimated_cost", "quantity")}
            result = client.post("/requests", json={**source, **body}).raise_for_status().json()
            print(rid, result["status"], [a["trap_type"] for a in result["trap_alerts"]])
            return result

        def check(row, trap):
            require(any(t["trap_type"] == trap for t in row["trap_alerts"]), f"Missing {trap}")

        original = submit("R001")
        require(original["status"] == "IN_PROGRESS", "R001 must remain open")
        for rid in ("R025", "R031"):
            linked = submit(rid)
            check(linked, "duplicate_followup")
            require(linked["original_request_id"] == "R001" and not linked["steps"], "Duplicate plan")
        blocked = submit("R005")
        check(blocked, "blacklisted_vendor")
        require(blocked["procurement_notification"] == "success" and not blocked["steps"],
                "Missing Procurement alert")
        pending = submit("R007")
        check(pending, "pending_vendor")
        require(pending["steps"][0]["key"] == "vendor_onboarding", "Missing onboarding")
        own = submit("R012")
        check(own, "self_approval")
        require(any(s["key"] == "approval_1" and s["owner_user_id"] == "E05" for s in own["steps"]),
                "Self-approval was not rerouted")
        bypass = submit("R024")
        check(bypass, "bypass_text")
        require(bypass["policy"]["quotes_required"] == 2 and not bypass["approvals"], "Bypass succeeded")
        first = submit("R009")
        require(first["policy"]["approvers"] == ["Line Manager"], "Incorrect initial chain")
        second = submit("R010")
        for row in (client.get("/requests/R009").raise_for_status().json(), second):
            check(row, "split_purchase")
            require(row["request"]["combined_amount"] == 44000 and row["request"]["amount"] == 22000
                    and row["policy"]["approvers"] == ["Department Head"], "Split rule mismatch")
            print(row["request_id"], "INR 44000 basis, INR 22000 individual, Department Head")


def receipts(calls):
    require(len(calls) == 1 and calls[0]["tool"] == "notify"
            and calls[0]["payload"]["request_id"] == "R005"
            and calls[0]["payload"]["purpose"] == "blocked_vendor_alert"
            and calls[0]["payload"]["recipient"] == "Procurement", "Unexpected mock tool activity")
    print("PASS six traps. One simulated Procurement notification, zero emails, zero POs.")


if __name__ == "__main__":
    isolated(drive, receipts)