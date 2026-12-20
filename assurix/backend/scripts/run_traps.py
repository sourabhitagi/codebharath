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
        linked = submit("R031")
        require(linked["original_request_id"] == "R001" and not linked["steps"], "Duplicate plan")
        blocked = submit("R005")
        check(blocked, "blacklisted_vendor")
        require(blocked["status"] == "BLOCKED", "Blacklist")
        pending = submit("R004")
        require(pending["steps"][0]["key"] == "vendor_onboarding", "Missing review")
        own = submit("R007")
        check(own, "self_approval")
        require(own["policy"]["proposed_owner_ids"][0] == "E12", "Self-approval")
        sensitive = submit("R011")
        require(sensitive["policy"]["security_review_required"], "Security review")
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