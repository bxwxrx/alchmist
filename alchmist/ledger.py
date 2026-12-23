"""Registro append-only com cadeia de hash e placar de previsões.

Cada linha carrega o hash da anterior: adulterar o passado quebra a
cadeia e a verificação aponta onde. Previsão registrada no dia zero é
pontuada contra o resultado real e contra um baseline declarado —
score sem baseline não prova nada.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


def _is_iso_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
        return True
    except (ValueError, TypeError):
        return False


def _due_reached(due: str, pred_ts: int, resolve_ts: int) -> bool:
    """Prazo vencido? Data ISO ou +Nsemanas a partir do registro."""
    m = re.fullmatch(r"\+(\d+)semanas", due or "")
    if m:
        return resolve_ts >= pred_ts + int(m.group(1)) * 7 * 86400
    try:
        due_date = date.fromisoformat(due)
    except (ValueError, TypeError):
        return False
    resolve_date = datetime.fromtimestamp(
        resolve_ts, tz=timezone.utc).date()
    return resolve_date >= due_date


def _hash(payload: dict, prev: str) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256((prev + raw).encode()).hexdigest()


class Ledger:
    _locks: dict[str, threading.Lock] = {}
    _locks_guard = threading.Lock()

    def __init__(self, path: str | Path):
        self.path = Path(path)
        with Ledger._locks_guard:
            self._lock = Ledger._locks.setdefault(
                str(self.path.resolve()), threading.Lock())
        self._prev = "GENESIS"
        if self.path.exists():
            for n, line in enumerate(
                    self.path.read_text(encoding="utf-8").splitlines(), 1):
                if line.strip():
                    try:
                        self._prev = json.loads(line)["hash"]
                    except (json.JSONDecodeError, KeyError, TypeError) as exc:
                        raise ValueError(
                            f"ledger corrompido na linha {n}: {self.path}"
                        ) from exc

    def append(self, kind: str, payload: dict) -> dict:
        # payload precisa ser JSON estrito: NaN/Infinity não entra
        json.dumps(payload, ensure_ascii=False, allow_nan=False)
        with self._lock:
            # relê a cauda: outra instância pode ter appendado antes
            if self.path.exists():
                lines = [l for l in self.path.read_text(
                    encoding="utf-8").splitlines() if l.strip()]
                if lines:
                    self._prev = json.loads(lines[-1])["hash"]
            entry = {"ts": int(time.time()), "kind": kind,
                     "payload": payload, "prev": self._prev}
            entry["hash"] = _hash(
                {k: entry[k] for k in ("ts", "kind", "payload", "prev")},
                self._prev)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            needs_newline = (self.path.exists()
                             and self.path.stat().st_size > 0
                             and not self.path.read_bytes().endswith(b"\n"))
            with self.path.open("a", encoding="utf-8") as fh:
                if needs_newline:
                    fh.write("\n")
                fh.write(json.dumps(entry, ensure_ascii=False,
                                    allow_nan=False) + "\n")
            self._prev = entry["hash"]
            return entry

    def entries(self, kind: str | None = None) -> list[dict]:
        if not self.path.exists():
            return []
        rows = []
        for n, line in enumerate(
                self.path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"ledger corrompido na linha {n}: {self.path}") from exc
        return [r for r in rows if kind is None or r.get("kind") == kind]

    def verify(self) -> dict:
        prev, n = "GENESIS", 0
        for row in self.entries():
            if set(row) != {"ts", "kind", "payload", "prev", "hash"}:
                return {"ok": False, "broken_at": n}
            expect = _hash(
                {k: row[k] for k in ("ts", "kind", "payload", "prev")}, prev)
            # aceita também o hash legado (sem prev) de ledgers antigos
            legacy = _hash(
                {k: row[k] for k in ("ts", "kind", "payload")}, prev)
            if row["prev"] != prev or row["hash"] not in (expect, legacy):
                return {"ok": False, "broken_at": n}
            prev, n = row["hash"], n + 1
        return {"ok": True, "entries": n, "head": prev}

    # --- placar de previsões -------------------------------------------------
    def predict(self, arena_id: str, metric: str, value: float,
                baseline: float, due: str) -> dict:
        for nome, numero in (("value", value), ("baseline", baseline)):
            if isinstance(numero, bool) or not isinstance(numero, (int, float)) \
                    or not math.isfinite(numero):
                raise ValueError(f"previsão com {nome} não finito: {numero}")
        if not (re.fullmatch(r"\+\d+semanas", due or "")
                or _is_iso_date(due)):
            raise ValueError(
                f"prazo inválido: {due!r} (use AAAA-MM-DD ou +Nsemanas)")
        return self.append("prediction", {
            "arena_id": arena_id, "metric": metric, "value": value,
            "baseline": baseline, "due": due})

    def resolve(self, arena_id: str, metric: str, actual: float) -> dict:
        if isinstance(actual, bool) or not isinstance(actual, (int, float)) \
                or not math.isfinite(actual):
            raise ValueError(f"resultado não finito: {actual}")
        return self.append("resolution", {
            "arena_id": arena_id, "metric": metric, "actual": actual})

    def scoreboard(self) -> dict:
        # Passe cronológico único: resolução só fecha previsão registrada
        # ANTES dela e com prazo vencido. Previsão registrada depois de
        # saber o resultado não pontua — é a promessa do placar.
        from collections import deque
        open_preds: dict[tuple, deque] = {}
        rows, wins, scored = [], 0, 0
        for e in self.entries():
            payload = e.get("payload", {})
            key = (payload.get("arena_id"), payload.get("metric"))
            if e.get("kind") == "prediction":
                open_preds.setdefault(key, deque()).append(
                    (e["ts"], payload))
            elif e.get("kind") == "resolution":
                queue = open_preds.get(key)
                if not queue:
                    continue
                pred_ts, p = queue[0]
                if not _due_reached(p.get("due", ""), pred_ts, e["ts"]):
                    continue
                queue.popleft()
                actual = payload["actual"]
                err = abs(p["value"] - actual)
                base_err = abs(p["baseline"] - actual)
                delta = base_err - err  # positivo = melhor que o baseline
                scored += 1
                wins += 1 if delta > 0 else 0
                rows.append({**p, "actual": actual, "error": err,
                             "baseline_error": base_err,
                             "delta": round(delta, 6)})
        return {"scored": scored, "wins_vs_baseline": wins,
                "win_rate": round(wins / scored, 4) if scored else None,
                "mean_delta": (round(sum(r["delta"] for r in rows) / scored, 6)
                               if scored else None),
                "rows": rows,
                "verdict": ("DADO_FALTANTE" if scored < 10 else
                            "PROVADO" if wins > scored / 2 else "REPROVADO")}
