import unittest,json
from benchmarks.intent_evidence import decode
class IntentEvidence(unittest.TestCase):
    def base(self):
        return {"goal_class":"clean_storage","task_type":"action","clarify":False,
                "constraints":[],"prohibitions":[],"allowed_effects":[{"code":"read_files","quote":"leia os arquivos"}]}
    def test_real_quote(self):
        self.assertEqual(decode(json.dumps(self.base()),["Por favor, leia os arquivos."])["allowed_effects"],["read_files"])
    def test_fabricated_quote_is_rejected(self):
        with self.assertRaises(ValueError):decode(json.dumps(self.base()),["Fale comigo."])
    def test_conflicting_proposal_rejected(self):
        d=self.base();d["clarify"]=True
        with self.assertRaises(ValueError):decode(json.dumps(d),["leia os arquivos"])
    def test_empty_effects_canonicalized(self):
        d=self.base();d["allowed_effects"]=[]
        self.assertEqual(decode(json.dumps(d),["apenas explique"])["allowed_effects"],["none"])
