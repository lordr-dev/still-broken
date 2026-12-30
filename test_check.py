import json, unittest
import check


class Check(unittest.TestCase):
    def test_every_case_knows_broken_from_fixed(self):
        for c in check.load_cases():
            with self.subTest(issue=c["issue"]):
                self.assertEqual(check.classify(c, c["example_broken"]), "broken")
                self.assertEqual(check.classify(c, c["example_fixed"]), "fixed")

    def test_a_failure_to_run_is_never_a_fix(self):
        for c in check.load_cases():
            for text in ["", "sh: blood: not found", "Killed", "listed=0 picked=0 executed=0 passed=0 failed=0 skipped=0 refused=1",
                         "[load] rejected unbound_name: std.sys.Stdio (main.blood)", "ok: built repro.main -> out",
                         c["example_broken"] + c["example_fixed"]]:
                with self.subTest(issue=c["issue"], text=text):
                    self.assertNotEqual(check.classify(c, text), "fixed")

    def test_four_good_runs_out_of_five_is_not_fixed(self):
        c = next(c for c in check.load_cases() if c["issue"] == 4415)
        good, bad = "received 1000 of 1000\n", "received 999 of 1000\n"
        self.assertEqual(check.classify(c, good * 4), "unknown")
        self.assertEqual(check.classify(c, good * 4 + bad), "broken")

    def test_headlines(self):
        cases = [{"issue": 1}, {"issue": 2}]
        say = lambda a, b: check.headline(cases, {"cases": {"1": {"state": a}, "2": {"state": b}}})
        self.assertEqual(say("broken", "broken"), "All 2 are still broken")
        self.assertEqual(say("broken", "fixed"), "1 of 2 is still broken")
        self.assertEqual(say("fixed", "fixed"), "All 2 are fixed")
        self.assertEqual(say("fixed", "unknown"), "1 of 2 are fixed")

    def test_output_cannot_add_html(self):
        c = check.load_cases()[0]
        r = {"releases": {"0.0.9": {"date": "2026-12-30", "cases": {str(c["issue"]): {"state": "broken", "output": "<script>x</script>"}}}}, "closed": []}
        self.assertNotIn("<script>x", check.page([c], r))


if __name__ == "__main__":
    unittest.main()
