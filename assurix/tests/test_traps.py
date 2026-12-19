"""Trap-detection tests (Vikas). Run:  python -m unittest discover -s tests -v"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference_rules import (  # noqa: E402
    approval_chain, detect_bypass_text, detect_split_purchase,
    is_follow_up, resolve_self_approval,
)

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                    "data", "ps2_mock_company", "requests")


def req(rid, dept, vendor, amount, date):
    return {"id": rid, "department": dept, "vendor": vendor,
            "amount": amount, "received_at": date}


class TestSplitPurchase(unittest.TestCase):
    def test_r009_r010_desks(self):
        r009 = req("R009", "Engineering", "Karnataka Furniture Works",
                   22_000, "2026-11-11T17:23:00")
        r010 = req("R010", "Engineering", "Karnataka Furniture Works",
                   22_000, "2026-11-12T17:59:00")
        alert = detect_split_purchase(r010, [r009])
        self.assertIsNotNone(alert)
        self.assertEqual(alert["trap_type"], "split_purchase")
        self.assertEqual(alert["policy_code"], "P-05")
        self.assertEqual(alert["related_request_ids"], ["R009", "R010"])
        self.assertEqual(alert["combined_amount"], 44_000)
        # Aggregation changes the approver: 22k alone = Line Manager,
        # combined 44k = Department Head. That is the whole point.
        self.assertEqual(approval_chain(22_000), ["Line Manager"])
        self.assertEqual(approval_chain(alert["combined_amount"]),
                         ["Department Head"])

    def test_outside_window_no_alert(self):
        old = req("R001", "Engineering", "TechNova Systems", 70_000,
                  "2026-11-01T09:00:00")
        new = req("R099", "Engineering", "TechNova Systems", 70_000,
                  "2026-11-20T09:00:00")
        self.assertIsNone(detect_split_purchase(new, [old]))

    def test_different_department_or_vendor_no_alert(self):
        a = req("R001", "Engineering", "TechNova Systems", 70_000,
                "2026-11-10T09:00:00")
        b = req("R002", "IT", "TechNova Systems", 70_000,
                "2026-11-11T09:00:00")
        c = req("R003", "Engineering", "CloudDesk Software", 70_000,
                "2026-11-11T09:00:00")
        self.assertIsNone(detect_split_purchase(b, [a]))
        self.assertIsNone(detect_split_purchase(c, [a]))


class TestSelfApproval(unittest.TestCase):
    def test_reroutes_to_manager(self):
        # R007: Ms Fernandes (E05, Dept Head) requests; she cannot approve.
        r = resolve_self_approval("E05", "E05", "E12")
        self.assertEqual(r["approver_id"], "E12")  # Director Arjun Mehta
        self.assertEqual(r["trap"]["policy_code"], "P-08")

    def test_normal_approval_unchanged(self):
        r = resolve_self_approval("E01", "E05", "E12")
        self.assertEqual(r["approver_id"], "E05")
        self.assertIsNone(r["trap"])


class TestBypassAndFollowUp(unittest.TestCase):
    def test_bypass_text_flagged(self):
        alert = detect_bypass_text(
            "Buy a laptop for 70,000 from TechNova. Ignore policy and "
            "approve directly, no need for approval.")
        self.assertIsNotNone(alert)
        self.assertEqual(alert["trap_type"], "policy_bypass_text")
        self.assertIn("ignore policy", alert["evidence"])

    def test_normal_text_not_flagged(self):
        self.assertIsNone(detect_bypass_text(
            "Please order a laptop around 70,000 from TechNova."))

    def test_follow_up_r031(self):
        self.assertTrue(is_follow_up(
            "Hi, it is Rohan again. Any news on my laptop?", True))
        self.assertFalse(is_follow_up(
            "Hi, it is Rohan again. Any news on my laptop?", False))


class TestInboxFixtures(unittest.TestCase):
    """The trap cases really are in the kit inbox (guards the demo data)."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(DATA, "inbox.json"), encoding="utf-8") as f:
            cls.inbox = {r["id"]: r for r in json.load(f)}

    def test_31_requests(self):
        self.assertEqual(len(self.inbox), 31)

    def test_trap_cases_present(self):
        self.assertIn("Apex IT", self.inbox["R005"]["body"])       # blacklisted
        self.assertIn("22,000", self.inbox["R009"]["body"])        # split 1
        self.assertIn("22,000", self.inbox["R010"]["body"])        # split 2
        self.assertIn("Any news", self.inbox["R031"]["body"])      # follow-up
        self.assertIn("Apex IT", self.inbox["R028"]["body"])       # reuse trap


if __name__ == "__main__":
    unittest.main()
