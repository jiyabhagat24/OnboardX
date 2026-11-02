"""RAG knowledge base over the KYC policy.

Uses ChromaDB when installed (with a small offline hashing embedder, so no
model download or API key is needed). If ChromaDB is missing or fails, falls
back to a pure-Python TF-IDF retriever with the same interface.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

RULES_FILE = Path(__file__).parent / "data" / "kyc_rules.md"
DIM = 384
_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = {"the", "a", "an", "of", "to", "and", "or", "be", "must", "is", "are", "on", "in", "for", "with", "by", "as", "at"}


@dataclass
class Rule:
    rule_id: str
    title: str
    severity: str
    text: str


def _tokens(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOP]


def load_rules(path: Path = RULES_FILE) -> list[Rule]:
    """Split the markdown policy into one chunk per '## KYC-xxx Title' section."""
    rules: list[Rule] = []
    for block in re.split(r"\n(?=## KYC-)", path.read_text(encoding="utf-8")):
        m = re.match(r"## (KYC-\d+) (.+)", block)
        if not m:
            continue
        body = block.split("\n", 1)[1].strip()
        sev = re.search(r"Severity:\s*(\w+)", body)
        text = re.sub(r"Severity:\s*\w+\s*", "", body).strip()
        rules.append(Rule(m.group(1), m.group(2).strip(), sev.group(1) if sev else "soft", text))
    return rules


def _hash_embed(text: str) -> list[float]:
    """Deterministic bag-of-words hashing embedding (offline, no model files)."""
    vec = [0.0] * DIM
    for tok in _tokens(text):
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        vec[h % DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class _HashEmbedding:
    """ChromaDB embedding function wrapper."""

    def __init__(self) -> None:
        pass

    def __call__(self, input):  # noqa: A002 - chroma API name
        return [_hash_embed(t) for t in input]

    @staticmethod
    def name() -> str:
        return "onboardx-hash-embedding"

    def get_config(self):
        return {}

    @staticmethod
    def build_from_config(config):
        return _HashEmbedding()


class _TfidfRetriever:
    def __init__(self, rules: list[Rule]) -> None:
        self.rules = rules
        docs = [_tokens(f"{r.title} {r.text}") for r in rules]
        n = len(docs)
        df = Counter(t for d in docs for t in set(d))
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self.vecs = [self._vec(d) for d in docs]

    def _vec(self, toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        v = {t: c * self.idf.get(t, 1.0) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    def query(self, text: str, k: int = 1) -> list[tuple[Rule, float]]:
        q = self._vec(_tokens(text))
        scored = [(r, sum(q.get(t, 0) * w for t, w in v.items())) for r, v in zip(self.rules, self.vecs)]
        return sorted(scored, key=lambda x: -x[1])[:k]


class KnowledgeBase:
    def __init__(self, prefer_chroma: bool = True) -> None:
        self.rules = load_rules()
        self.by_id = {r.rule_id: r for r in self.rules}
        self.backend = "tfidf"
        self._chroma = None
        self._tfidf = _TfidfRetriever(self.rules)
        if prefer_chroma:
            try:
                import chromadb

                client = chromadb.EphemeralClient()
                try:
                    client.delete_collection("kyc_rules")
                except Exception:
                    pass
                col = client.create_collection("kyc_rules", embedding_function=_HashEmbedding())
                col.add(
                    ids=[r.rule_id for r in self.rules],
                    documents=[f"{r.title}. {r.text}" for r in self.rules],
                )
                self._chroma = col
                self.backend = "chromadb"
            except Exception:
                self._chroma = None

    def retrieve(self, query: str, k: int = 1) -> list[Rule]:
        if self._chroma is not None:
            try:
                res = self._chroma.query(query_texts=[query], n_results=k)
                return [self.by_id[i] for i in res["ids"][0]]
            except Exception:
                pass
        return [r for r, _ in self._tfidf.query(query, k)]


_kb: KnowledgeBase | None = None


def get_kb() -> KnowledgeBase:
    global _kb
    if _kb is None:
        _kb = KnowledgeBase()
    return _kb
