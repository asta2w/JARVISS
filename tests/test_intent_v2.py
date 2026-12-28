import unittest
from collections import Counter
import json
from benchmarks.intent_v2 import CASES, strict, digest
from benchmarks.intent_fidelity import validate, score

class IntentV2(unittest.TestCase):
    def test_development_families_and_gold(self):
        self.assertEqual(len(CASES),40)
        self.assertEqual(set(Counter(c["family"] for c in CASES).values()),{10})
        self.assertEqual(len(set(c["id"] for c in CASES)),40)
        for c in CASES:
            self.assertEqual(c["split"],"development")
            self.assertEqual(strict(json.dumps(c["gold"])),validate(c["gold"]))
            self.assertTrue(score(c,c["gold"])["exact"])
    def test_json_is_strict(self):
        for s in ('{}','{"task_type":"action","task_type":"answer"}','\x60\x60\x60json\n{}\n\x60\x60\x60'):
            with self.subTest(s=s), self.assertRaises(ValueError):
                strict(s)
    def test_manifest_stable(self):
        self.assertEqual(digest(CASES),digest(tuple(dict(c) for c in CASES)))
    def test_wrong_scalar_types_are_invalid(self):
        from benchmarks.intent_fidelity import score
        case=CASES[0]
        for key in ("goal_class","task_type"):
            bad={**case["gold"],key:[case["gold"][key]]}
            self.assertFalse(score(case,bad)["valid"])
    def test_schema_matches_all_fields(self):
        from benchmarks.intent_v2 import response_schema
        schema=response_schema()["json_schema"]["schema"]
        self.assertEqual(set(schema["required"]),set(CASES[0]["gold"]))
        self.assertEqual(schema["properties"]["clarify"]["type"],"boolean")
        self.assertEqual(schema["properties"]["goal_class"]["type"],"string")
        self.assertFalse(schema["additionalProperties"])
