import unittest
from jarvis.memory import Memory
from jarvis.retrieval import HybridIndex


class FakeEmbedder:
    def __init__(self):
        self.calls = []
        self.fail = False
    def __call__(self, texts, *, query=False):
        self.calls.append((tuple(texts), query))
        if self.fail:
            raise OSError("offline")
        return [[1, 0] if t in ("gosto de felinos", "animais que prefiro", "felinos") else [0, 1]
                for t in texts]


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.provider = FakeEmbedder()
        self.mem = Memory(":memory:", embedder=self.provider)
        self.a = self.mem.remember("personal", "gosto de felinos")
        self.b = self.mem.remember("personal", "toco piano")
    def tearDown(self):
        self.mem.close()
    def test_paraphrase_without_lexical_overlap(self):
        self.assertEqual([r["id"] for r in self.mem.search("animais que prefiro")], [self.a])
        self.assertEqual(self.mem.index.mode, "hybrid")
    def test_cache_reused(self):
        self.mem.search("felinos")
        self.mem.search("animais que prefiro")
        self.assertEqual(sum(not query for _, query in self.provider.calls), 1)
    def test_revision_and_forget(self):
        self.mem.search("felinos")
        c = self.mem.remember("personal", "toco piano", self.a)
        self.assertNotIn(self.a, [r["id"] for r in self.mem.search("felinos")])
        self.mem.forget(c)
        self.assertFalse(self.mem.search("felinos"))
        self.assertFalse(any("felinos" in text for _, text in self.mem.index.cache))
    def test_fallback_on_error(self):
        self.mem.search("felinos")
        self.provider.fail = True
        self.assertEqual([r["id"] for r in self.mem.search("felinos")], [self.a])
        self.assertEqual(self.mem.index.mode, "lexical_fallback")
        self.assertEqual(self.mem.index.cache, {})
    def test_malformed_vectors_fall_back(self):
        for vector in ([0, 0], [float("nan"), 1], ["x", 1], [float("inf"), 0]):
            self.mem.index = HybridIndex(lambda texts, **kw: [vector for _ in texts])
            self.assertEqual(self.mem.search("felinos")[0]["id"], self.a)
            self.assertEqual(self.mem.index.mode, "lexical_fallback")
    def test_dimension_mismatch(self):
        self.mem.index = HybridIndex(lambda texts, query=False: [[1] if query else [1, 0] for _ in texts])
        self.assertEqual(self.mem.search("felinos")[0]["id"], self.a)
        self.assertEqual(self.mem.index.mode, "lexical_fallback")
    def test_large_corpus_does_not_call_backend(self):
        self.mem.index.max_records = 1
        self.assertEqual(self.mem.search("felinos")[0]["id"], self.a)
        self.assertFalse(self.provider.calls)
    def test_default_is_lexical(self):
        with self.assertRaises(TypeError):
            Memory(":memory:", self.provider)
        plain = Memory(":memory:")
        try:
            plain.remember("personal", "gosto de felinos")
            self.assertEqual(plain.search("animais que prefiro"), [])
        finally:
            plain.close()
