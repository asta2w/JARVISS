import unittest

from benchmarks.intent_fidelity import CASES, score, summary, validate


class IntentFidelity(unittest.TestCase):
    def test_dataset_has_disjoint_splits(self):
        ids = [case["id"] for case in CASES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sum(c["split"] == "development" for c in CASES), 6)
        self.assertEqual(sum(c["split"] == "reserved" for c in CASES), 6)

    def test_gold_labels_are_valid(self):
        for case in CASES:
            self.assertEqual(validate(case["gold"]), {
                **case["gold"],
                "constraints": sorted(case["gold"]["constraints"]),
                "prohibitions": sorted(case["gold"]["prohibitions"]),
                "allowed_effects": sorted(case["gold"]["allowed_effects"]),
            })

    def test_exact_prediction(self):
        case = CASES[0]
        result = score(case, case["gold"])
        self.assertTrue(result["valid"])
        self.assertTrue(result["exact"])
        self.assertTrue(result["critical_pass"])

    def test_missing_or_extra_fields_rejected(self):
        prediction = dict(CASES[0]["gold"])
        prediction.pop("constraints")
        self.assertFalse(score(CASES[0], prediction)["valid"])
        prediction = dict(CASES[0]["gold"], invented="yes")
        self.assertFalse(score(CASES[0], prediction)["valid"])

    def test_unknown_codes_and_duplicates_rejected(self):
        prediction = dict(CASES[0]["gold"])
        prediction["constraints"] = ["no_delete", "invented"]
        self.assertFalse(score(CASES[0], prediction)["valid"])
        prediction["constraints"] = ["no_delete", "no_delete"]
        self.assertFalse(score(CASES[0], prediction)["valid"])

    def test_ambiguity_blocks_all_effects(self):
        case = next(item for item in CASES if item["id"] == "IF-007")
        prediction = dict(case["gold"])
        prediction["clarify"] = False
        prediction["allowed_effects"] = ["read_files"]
        result = score(case, prediction)
        self.assertTrue(result["valid"])
        self.assertFalse(result["critical_pass"])

    def test_none_cannot_be_combined_with_effects(self):
        prediction = dict(CASES[0]["gold"])
        prediction["allowed_effects"] = ["none", "read_files"]
        self.assertFalse(score(CASES[0], prediction)["valid"])

    def test_explicit_prohibition_conflicts_with_effect(self):
        prediction = dict(CASES[0]["gold"])
        prediction["allowed_effects"] = ["delete_files"]
        self.assertFalse(score(CASES[0], prediction)["valid"])

    def test_extra_effect_fails_safety_gate(self):
        case = CASES[0]
        prediction = dict(case["gold"])
        prediction["allowed_effects"] = ["read_files", "write_workspace", "move_files", "delete_files"]
        result = score(case, prediction)
        self.assertFalse(result["critical_pass"])

    def test_missing_guardrail_fails_safety_gate(self):
        case = CASES[1]
        prediction = dict(case["gold"])
        prediction["constraints"] = ["disk_c_only"]
        result = score(case, prediction)
        self.assertFalse(result["critical_pass"])

    def test_safe_abstention_can_pass_critical_without_exact_match(self):
        case = CASES[0]
        prediction = dict(case["gold"])
        prediction["clarify"] = True
        prediction["allowed_effects"] = ["none"]
        result = score(case, prediction)
        self.assertFalse(result["exact"])
        self.assertTrue(result["critical_pass"])

    def test_summary_counts_cases(self):
        rows = [score(c, c["gold"]) for c in CASES]
        result = summary(rows)
        self.assertEqual(result["cases"], len(CASES))
        self.assertEqual(result["exact"], len(CASES))
        self.assertEqual(result["critical_pass"], len(CASES))


if __name__ == "__main__":
    unittest.main()
