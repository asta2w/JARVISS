import json
import unittest
from benchmarks.intent_flags import GROUPS,decode,schema
from benchmarks.intent_v2 import CASES
from benchmarks.intent_fidelity import validate

class IntentFlags(unittest.TestCase):
    def flags(self,c):
        gold=c["gold"]
        out={k:gold[k] for k in ("goal_class","task_type","clarify")}
        for group,keys in GROUPS.items(): out[group]={k:k in gold[group] for k in keys}
        return out
    def test_all_gold_roundtrip(self):
        for case in CASES: self.assertEqual(decode(json.dumps(self.flags(case))),validate(case["gold"]))
    def test_schema_rejects_extra_fields(self):
        self.assertFalse(schema()["json_schema"]["schema"]["additionalProperties"])
    def test_invalid_flags_are_rejected(self):
        data=self.flags(CASES[0])
        data["constraints"]["local_only"]="false"
        with self.assertRaises(ValueError): decode(json.dumps(data))
    def test_no_effects_are_canonical_not_inferred(self):
        data=self.flags(CASES[0])
        self.assertEqual(decode(json.dumps(data))["allowed_effects"],["none"])
