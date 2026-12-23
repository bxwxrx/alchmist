"""Memória local com recall BM25 simples. Sem nuvem, sem chave."""
from __future__ import annotations

import json
import math
import re
import sqlite3
import threading
import unicodedata
import time
from pathlib import Path

_WORD = re.compile(r"[^\W_]+", re.UNICODE)


def _tokens(text: str) -> list[str]:
    # sem acento dos dois lados: "rosé" acha "rose" e vice-versa
    norm = unicodedata.normalize("NFKD", text.lower())
    norm = "".join(c for c in norm if not unicodedata.combining(c))
    return _WORD.findall(norm)


class Memory:
    def __init__(self, path: str | Path = ":memory:"):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS notes("
            "id INTEGER PRIMARY KEY, ts INTEGER, kind TEXT, text TEXT)")
        self.db.commit()

    def remember(self, text: str, kind: str = "note") -> int:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("nota vazia não entra na memória")
        with self._lock:
            cur = self.db.execute(
                "INSERT INTO notes(ts,kind,text) VALUES (?,?,?)",
                (int(time.time()), kind, text))
            self.db.commit()
            return int(cur.lastrowid)

    def recall(self, query: str, k: int = 5) -> list[dict]:
        if k <= 0:
            return []
        rows = self.db.execute("SELECT id,kind,text FROM notes").fetchall()
        if not rows:
            return []
        docs = [(r[0], r[1], r[2], _tokens(r[2])) for r in rows]
        avg = sum(len(d[3]) for d in docs) / len(docs) or 1
        df: dict[str, int] = {}
        for _, _, _, toks in docs:
            for t in set(toks):
                df[t] = df.get(t, 0) + 1
        q = list(dict.fromkeys(_tokens(query)))  # repetido não dobra
        scored = []
        for nid, kind, text, toks in docs:
            score = 0.0
            for term in q:
                if term not in toks:
                    continue
                idf = math.log(1 + (len(docs) - df[term] + 0.5) / (df[term] + 0.5))
                tf = toks.count(term)
                score += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * len(toks) / avg))
            if score > 0:
                scored.append({"id": nid, "kind": kind, "text": text,
                               "score": round(score, 4)})
        return sorted(scored, key=lambda r: -r["score"])[:k]

    def close(self) -> None:
        self.db.close()

    def export_json(self) -> str:
        rows = self.db.execute("SELECT id,ts,kind,text FROM notes").fetchall()
        return json.dumps([{"id": r[0], "ts": r[1], "kind": r[2], "text": r[3]}
                           for r in rows], ensure_ascii=False, indent=2)
