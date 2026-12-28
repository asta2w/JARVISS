import unittest
from benchmarks.world_lab import Fact, World, Trial, Capability, HYPOTHESES, learn, challenge, effort


class Lab(unittest.TestCase):
    def test_revision(self):
        for indexed in (False,True):
            w=World([Fact("a","constraint","old"),Fact("b","decision","keep"),
                     Fact("c","hypothesis","x",("a",)),Fact("d","expected","y",("b","c"))],indexed)
            self.assertEqual(w.revise("a","new"),["c","d"])
            self.assertFalse(w.rows["b"].stale)
            with self.assertRaises(ValueError): w.confirm("c","late",0)
            with self.assertRaises(ValueError): w.confirm("d","early",1)
            w.confirm("c","new",1)
            w.confirm("d","ok",1)
            self.assertFalse(w.rows["d"].stale)

    def test_no_cycle(self):
        with self.assertRaises(ValueError): World([Fact("a","objective","x",("a",))])

    def test_capability(self):
        c=Capability("reler arquivo","v2",frozenset({"leitor"}),frozenset({"local"}),("8 KiB",))
        available={"leitor","local"}
        c.trials=[Trial("A","v2",True,True,10,"mesma")]*50
        c.trials.append(Trial("B","v1",True,True,1,"antiga"))
        self.assertFalse(c.describe(available)["supported"])
        c.trials.extend(Trial(k,"v2",True,True,12,k) for k in ("B","C"))
        self.assertFalse(c.describe({"local"})["available"])
        self.assertTrue(c.describe(available)["supported"])
        c.trials.append(Trial("D","v2",False,True,12,"contradição"))
        self.assertFalse(c.describe(available)["supported"])

    def test_transfer(self):
        for table in HYPOTHESES:
            guess,trace,_=learn(table.__getitem__,5)
            self.assertEqual(guess,table)
            checked,log=challenge(guess,trace,table.__getitem__,8)
            self.assertEqual(checked,table)
            self.assertEqual(len({r[0] for r in trace+log}),8)

    def test_order(self):
        from benchmarks.pt_order import parse,sample
        import json
        for letters,_,answer in sample(10):
            a,b,c=answer
            self.assertEqual(parse("formal",letters,json.dumps([[a,b],[b,c]])),answer)
            self.assertIsNone(parse("formal",letters,json.dumps([[b,a],[b,c]])))
            self.assertIsNone(parse("formal",letters,json.dumps([[a,b],[b,a]])))
            self.assertEqual(parse("direto",letters,answer),answer)

    def test_effort(self):
        self.assertEqual(effort(),"direct")
        self.assertEqual(effort(unverified=True),"verify")
        self.assertEqual(effort(conflict=True,alternative_supported=True),"independent_model")
        self.assertEqual(effort(external_gap=True),"research_if_authorized")
