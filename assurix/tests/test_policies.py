"""Policy-engine tests (Vikas). Run:  python -m unittest discover -s tests -v
Also runs under pytest:  python -m pytest tests/
Stdlib only -- no install needed, works offline.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference_rules import (  # noqa: E402
    approval_chain, budget_decision, needs_it_security_review,
    quotes_required, sandbox_evaluate, transition_allowed, vendor_decision,
)


class TestP01ApprovalMatrix(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(approval_chain(1), ["Line Manager"])
        self.assertEqual(approval_chain(25_000), ["Line Manager"])
        self.assertEqual(approval_chain(25_001), ["Department Head"])
        self.assertEqual(approval_chain(100_000), ["Department Head"])
        self.assertEqual(approval_chain(100_001),
                         ["Department Head", "Finance Head"])
        self.assertEqual(approval_chain(500_000),
                         ["Department Head", "Finance Head"])
        self.assertEqual(approval_chain(500_001),
                         ["Department Head", "Finance Head", "Director"])

    def test_missing_amount_never_guessed(self):
        self.assertEqual(approval_chain(None), [])
        self.assertEqual(approval_chain(0), [])

    def test_demo_amounts(self):
        # Blueprint sandbox demo drag: 24k -> 70k -> 2.10L -> 6.20L
        self.assertEqual(approval_chain(24_000), ["Line Manager"])
        self.assertEqual(approval_chain(70_000), ["Department Head"])
        self.assertEqual(len(approval_chain(210_000)), 2)
        self.assertEqual(len(approval_chain(620_000)), 3)


class TestP02Quotes(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(quotes_required(50_000), 0)
        self.assertEqual(quotes_required(50_001), 2)
        self.assertEqual(quotes_required(200_000), 2)
        self.assertEqual(quotes_required(200_001), 3)
        self.assertEqual(quotes_required(70_000), 2)   # R001
        self.assertEqual(quotes_required(620_000), 3)  # R029 / sandbox


class TestP03Vendors(unittest.TestCase):
    def test_vendor_gate(self):
        self.assertEqual(vendor_decision("approved")[0], "proceed")
        self.assertEqual(vendor_decision("blacklisted")[0],
                         "block_reject_notify_procurement")   # R005 Apex IT
        self.assertEqual(vendor_decision("pending_onboarding")[0],
                         "pause_vendor_onboarding")           # Shree Ganesh
        self.assertEqual(vendor_decision("unknown")[0],
                         "pause_vendor_not_approved")

    def test_it_security_review(self):
        # R011 DataSafe Analytics for HR data
        self.assertTrue(needs_it_security_review(
            "software", "Needs IT security review for employee data",
            "subscribe for HR analytics"))
        self.assertTrue(needs_it_security_review(
            "software", "", "tool for employee data"))
        self.assertFalse(needs_it_security_review(
            "it_hardware", "", "new laptop"))


class TestP04Budget(unittest.TestCase):
    def test_budget(self):
        self.assertEqual(budget_decision(70_000, 380_000)[0],
                         "within_budget")        # R001 Engineering
        self.assertEqual(budget_decision(180_000, 60_000)[0],
                         "exception_required")   # R003 Operations
        self.assertEqual(budget_decision(None, 60_000)[0], "missing_amount")


class TestSandbox(unittest.TestCase):
    def test_blueprint_example(self):
        r = sandbox_evaluate(620_000, "approved", quote_count=2,
                             budget_remaining=380_000)
        self.assertEqual(r["approvers"],
                         ["Department Head", "Finance Head", "Director"])
        self.assertEqual(r["quotes_required"], 3)
        self.assertFalse(r["quotes_satisfied"])
        self.assertEqual(r["budget_status"], "exception_required")
        self.assertFalse(r["writes_to_database"])

    def test_blacklisted_in_sandbox(self):
        r = sandbox_evaluate(60_000, "blacklisted", 2, 380_000)
        self.assertEqual(r["vendor_decision"],
                         "block_reject_notify_procurement")

    def test_leave_shows_delegate(self):
        r = sandbox_evaluate(70_000, "approved", 2, 380_000,
                             approver_on_leave=True, delegate_name="Shweta Pawar")
        self.assertEqual(r["delegate"], "Shweta Pawar")
        self.assertIn("P-07", r["policy_codes"])


class TestStateMachine(unittest.TestCase):
    def test_happy_path(self):
        path = ["SUBMITTED", "PARSED", "POLICY_CHECKED", "IN_PROGRESS",
                "WAITING_APPROVAL", "APPROVED", "EXECUTING", "COMPLETED"]
        for a, b in zip(path, path[1:]):
            self.assertTrue(transition_allowed(a, b), f"{a}->{b}")

    def test_no_auto_approval_or_skips(self):
        self.assertFalse(transition_allowed("WAITING_APPROVAL", "EXECUTING"))
        self.assertFalse(transition_allowed("IN_PROGRESS", "COMPLETED"))
        self.assertFalse(transition_allowed("REJECTED", "IN_PROGRESS"))
        self.assertFalse(transition_allowed("COMPLETED", "EXECUTING"))


if __name__ == "__main__":
    unittest.main()
