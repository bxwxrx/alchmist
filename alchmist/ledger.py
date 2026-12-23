"""Registro append-only com cadeia de hash e placar de previsões.

Cada linha carrega o hash da anterior: adulterar o passado quebra a
cadeia e a verificação aponta onde. Previsão registrada no dia zero é
pontuada contra o resultado real e contra um baseline declarado —
score sem baseline não prova nada.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path


def _hash(payload: dict, prev: str) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256((prev + raw).encode()).hexdigest()


class Ledger:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._prev = "GENESIS"
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._prev = json.loads(line)["hash"]

    def append(self, kind: str, payload: dict) -> dict:
        entry = {"ts": int(time.time()), "kind": kind, "payload": payload,
                 "prev": self._prev}
        entry["hash"] = _hash({k: entry[k] for k in ("ts", "kind", "payload")},
                              self._prev)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._prev = entry["hash"]
        return entry

    def entries(self, kind: str | None = None) -> list[dict]:
        if not self.path.exists():
            return []
        rows = [json.loads(l) for l in
                self.path.read_text(encoding="utf-8").splitlines() if l.strip()]
        return [r for r in rows if kind is None or r["kind"] == kind]

    def verify(self) -> dict:
        prev, n = "GENESIS", 0
        for row in self.entries():
            expect = _hash({k: row[k] for k in ("ts", "kind", "payload")}, prev)
            if row["prev"] != prev or row["hash"] != expect:
                return {"ok": False, "broken_at": n}
            prev, n = row["hash"], n + 1
        return {"ok": True, "entries": n}

    # --- placar de previsões -------------------------------------------------
    def predict(self, arena_id: str, metric: str, value: float,
                baseline: float, due: str) -> dict:
        return self.append("prediction", {
            "arena_id": arena_id, "metric": metric, "value": value,
            "baseline": baseline, "due": due})

    def resolve(self, arena_id: str, metric: str, actual: float) -> dict:
        return self.append("resolution", {
            "arena_id": arena_id, "metric": metric, "actual": actual})

    def scoreboard(self) -> dict:
        preds = {(e["payload"]["arena_id"], e["payload"]["metric"]): e["payload"]
                 for e in self.entries("prediction")}
        rows, wins, scored = [], 0, 0
        for e in self.entries("resolution"):
            key = (e["payload"]["arena_id"], e["payload"]["metric"])
            if key not in preds:
                continue
            p, actual = preds[key], e["payload"]["actual"]
            err = abs(p["value"] - actual)
            base_err = abs(p["baseline"] - actual)
            delta = base_err - err  # positivo = melhor que o baseline
            scored += 1
            wins += 1 if delta > 0 else 0
            rows.append({**p, "actual": actual, "error": err,
                         "baseline_error": base_err, "delta": round(delta, 6)})
        return {"scored": scored, "wins_vs_baseline": wins,
                "win_rate": round(wins / scored, 4) if scored else None,
                "mean_delta": (round(sum(r["delta"] for r in rows) / scored, 6)
                               if scored else None),
                "rows": rows,
                "verdict": ("DADO_FALTANTE" if scored < 10 else
                            "PROVADO" if wins > scored / 2 else "REPROVADO")}
