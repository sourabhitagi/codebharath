"""Run read-only policy previews against the local ASSURIX API."""
import httpx


def main():
    base = dict(amount=620000, vendor="TechNova Systems", department="Engineering",
                quote_count=2, approver_on_leave=False)
    scenarios = [
        ("24k", {"amount": 24000}), ("70k", {"amount": 70000}),
        ("210k", {"amount": 210000}), ("620k", {}),
        ("Three quotes", {"quote_count": 3}),
        ("Operations", {"department": "Operations"}),
        ("Leave", {"approver_on_leave": True}),
        ("Blacklisted", {"vendor": "V08"}), ("Pending", {"vendor": "V09"}),
        ("Software", {"vendor": "V04"}),
    ]
    print("ASSURIX | Read-only simulations | INR")
    with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=10) as api:
        for label, changes in scenarios:
            body = {**base, **changes}
            result = api.post("/sandbox/evaluate", json=body).raise_for_status().json()
            roles = " -> ".join(result["approvers"]) or result["decision"]
            print(f"\n{label:13} {body['amount']:>8,}  {roles}")
            print("  Vendor", result["vendor_status"], "| Budget", result["budget_status"],
                  "| Quotes required", result["quotes_required"], "| Missing", result["quotes_missing"])
            if result["delegate"]:
                print("  Delegate", result["delegate"])
            if result["security_review_required"]:
                print("  IT Security review required")


if __name__ == "__main__":
    main()