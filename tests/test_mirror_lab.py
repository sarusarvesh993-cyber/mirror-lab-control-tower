import unittest
from mirror_lab.core import generate_sample, run_all, run_control_tower, summarise

class MirrorLabTests(unittest.TestCase):
    def test_sample_has_duplicates(self):
        e = generate_sample()
        self.assertGreater(len(e), 120)
        self.assertTrue(any(x.duplicate_of for x in e))
    def test_tower_leaks_less_than_manual(self):
        r = run_all()
        self.assertLess(r["control_tower"]["leakage_pct"], r["manual_baseline"]["leakage_pct"])
    def test_human_cases_escalate(self):
        e = generate_sample()
        outcomes, _ = run_control_tower(e)
        self.assertGreater(sum(o.escalated for o in outcomes), 0)
    def test_duplicates_merged_not_double_counted(self):
        e = generate_sample()
        outcomes, _ = run_control_tower(e)
        self.assertGreater(summarise(outcomes)["duplicates_merged"], 0)
    def test_labelled_sample(self):
        self.assertIn("sample", run_all()["label"])

if __name__ == "__main__":
    unittest.main()
