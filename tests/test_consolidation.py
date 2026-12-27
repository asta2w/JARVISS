import unittest
from jarvis.consolidation import review, suggestions, undo
from jarvis.memory import Memory


class Consolidation(unittest.TestCase):
    def setUp(self):
        self.mem=Memory(":memory:")
        self.addCleanup(self.mem.close)
        self.a=self.mem.remember("personal","Local de estudo = sala norte")
        self.b=self.mem.remember("personal","Local de estudo = sala sul")
        self.pair=suggestions(self.mem)[0]

    def test_manual_and_rollback(self):
        with self.assertRaises(PermissionError): review(self.mem,self.pair,"alteração")
        merged=review(self.mem,self.pair,"Estudo no laboratório",approved=True)
        self.assertEqual([x["id"] for x in self.mem.search("estudo")],[merged])
        self.assertEqual(self.mem.db.execute("SELECT left_id,right_id FROM memory_reviews").fetchone(),(self.a,self.b))
        with self.assertRaises(PermissionError): undo(self.mem,merged)
        undo(self.mem,merged,approved=True)
        self.assertEqual(len(self.mem.search("estudo")),2)
        with self.assertRaises(ValueError): undo(self.mem,merged,approved=True)
        self.assertEqual(len(suggestions(self.mem)),1)

    def test_keep_is_not_merge(self):
        review(self.mem,self.pair,None,approved=True)
        self.assertFalse(suggestions(self.mem))
        self.assertEqual(len(self.mem.search("estudo")),2)
        with self.assertRaises(ValueError): review(self.mem,self.pair,"outro",approved=True)

    def test_stale(self):
        self.mem.remember("personal","Outro local",self.b)
        with self.assertRaises(ValueError): review(self.mem,self.pair,"outro",approved=True)
        self.assertTrue(self.mem.export()[0]["active"])

    def test_deleted_source(self):
        merged=review(self.mem,self.pair,"Sala oeste",approved=True)
        self.mem.forget(self.a)
        with self.assertRaises(ValueError): undo(self.mem,merged,approved=True)
        self.assertFalse(self.mem.search("oeste"))
        self.assertFalse(next(row for row in self.mem.export() if row["id"]==merged)["active"])

    def test_revision_blocks_undo(self):
        merged=review(self.mem,self.pair,"Sala oeste",approved=True)
        self.mem.remember("personal","Sala leste",merged)
        with self.assertRaises(ValueError): undo(self.mem,merged,approved=True)
        self.assertEqual(sum(x["active"] for x in self.mem.export()),1)

    def test_duplicates_filter(self):
        self.mem.remember("semantic","Café gelado")
        self.mem.remember("semantic","CAFÉ  gelado")
        self.mem.remember("personal","Café gelado")
        self.mem.save_style("tom","casual")
        self.assertEqual([x[0] for x in suggestions(self.mem)],["Duplicata provável","Valores a comparar"])

    def test_invalid_version(self):
        for text in (" ","x"*2001):
            with self.assertRaises(ValueError): review(self.mem,self.pair,text,approved=True)
        self.assertEqual(len(self.mem.export()),2)
