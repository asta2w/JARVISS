"""Optional hybrid retrieval over owner-approved, active records only."""
import math


def unit(vector):
    if not isinstance(vector, (tuple, list)) or not 1 <= len(vector) <= 4096:
        raise ValueError("Invalid embedding shape")
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in vector):
        raise ValueError("Invalid embedding value")
    norm = math.hypot(*vector)
    if not math.isfinite(norm) or norm == 0:
        raise ValueError("Invalid embedding norm")
    return tuple(x / norm for x in vector)


class HybridIndex:
    """Bounded, reconstructible RAM index. No changes to SQLite schema."""
    def __init__(self, embedder, threshold=0.65, max_records=64):
        if not 0 <= threshold <= 1 or not 1 <= max_records <= 128:
            raise ValueError("Invalid retrieval limits")
        self.embedder = embedder
        self.threshold = threshold
        self.max_records = max_records
        self.cache = {}
        self.mode = "lexical"

    def clear(self):
        self.cache.clear()

    def _vectors(self, texts, query=False):
        raw = self.embedder(texts, query=query)
        if not isinstance(raw, (list, tuple)) or len(raw) != len(texts):
            raise ValueError("Invalid embedding count")
        return [unit(vector) for vector in raw]

    def rank(self, query, rows, lexical):
        self.mode = "lexical"
        if len(rows) > self.max_records or len(query) > 2000 or not rows:
            self.clear()
            return lexical
        try:
            active = {(row[0], row[2]) for row in rows}
            self.cache = {key: value for key, value in self.cache.items() if key in active}
            missing = sorted(active - self.cache.keys())
            for start in range(0, len(missing), 8):
                batch = missing[start:start + 8]
                vectors = self._vectors([text for _, text in batch])
                self.cache.update(zip(batch, vectors))
            q = self._vectors([query], query=True)[0]
            scores = []
            for row in rows:
                v = self.cache[(row[0], row[2])]
                if len(v) != len(q):
                    raise ValueError("Embedding dimension changed")
                similarity = math.fsum(a * b for a, b in zip(q, v))
                if similarity >= self.threshold:
                    scores.append((similarity, row))
            scores.sort(key=lambda item: (item[0], item[1][4], item[1][0]), reverse=True)
            semantic = [row for _, row in scores]
            # Reciprocal rank fusion does not mix incompatible raw scores.
            fused = {}
            for ranking in (lexical, semantic):
                for i, row in enumerate(ranking[:10], 1):
                    fused[row] = fused.get(row, 0.0) + 1 / (10 + i)
            self.mode = "hybrid"
            return sorted(fused, key=lambda row: (fused[row], row[4], row[0]), reverse=True)
        except Exception:
            # Retrieval must not fail if the optional model is unavailable.
            self.clear()
            self.mode = "lexical_fallback"
            return lexical
