import tempfile
import unittest
from pathlib import Path

from invoice_match.generate import Planted, generate
from invoice_match.match import norm_ref, reconcile


class NormRefTest(unittest.TestCase):
    def test_same_order_written_differently(self):
        for raw in ("10001", "ORD-010001", "ord-010001 ", "#10001"):
            self.assertEqual(norm_ref(raw), "10001")

    def test_none_and_text(self):
        self.assertIsNone(norm_ref(None))
        self.assertEqual(norm_ref(" abc "), "ABC")


class ReconcileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.data = Path(cls.tmp.name)
        cls.planted = Planted()
        generate(cls.data, n_orders=400, seed=7, planted=cls.planted)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_finds_exactly_the_planted_problems(self):
        by_rule = reconcile(self.data).by_rule
        self.assertEqual(by_rule["MISSING_INVOICE"], self.planted.missing_invoice)
        self.assertEqual(by_rule["AMOUNT_MISMATCH"], self.planted.amount_mismatch)
        self.assertEqual(by_rule["CANCELLED_WITHOUT_CREDIT_NOTE"], self.planted.cancelled_without_credit_note)
        self.assertEqual(by_rule["INVOICE_WITHOUT_ORDER"], self.planted.orphan_invoice)

    def test_naive_match_raises_false_alarms(self):
        planted_total = sum(vars(self.planted).values())
        self.assertGreater(len(reconcile(self.data, naive=True).exceptions), planted_total)

    def test_zero_tolerance_flags_rounding(self):
        strict = reconcile(self.data, tolerance=0.0).by_rule["AMOUNT_MISMATCH"]
        self.assertGreater(strict, self.planted.amount_mismatch)

    def test_rejects_negative_tolerance(self):
        with self.assertRaises(ValueError):
            reconcile(self.data, tolerance=-1)


if __name__ == "__main__":
    unittest.main()
