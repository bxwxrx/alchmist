"""Motor da Arena: ataque, defesa, painel com divergência, recombinação.

Diferente de torneio comum:
- cada candidato é atacado e defende antes de ser julgado;
- painel de juízes independentes, divergência explícita e veto
  minoritário quando um juiz aponta ataque fatal;
- evidência é selo: número sem fonte rebaixa o selo, não mata a ideia;
  DADO_FALTANTE rotula o experimento sem bloquear a exploração;
- campeão × vice recombinam num filho que precisa vencer o pai;
- rating Bradley-Terry simples sobre todas as partidas;
- tudo registrado em ledger append-only com hash.
"""
from __future__ import annotations

import math
import statistics
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from .evidence import evidence_gate
from .ledger import Ledger

RUBRIC = {"impacto": 0.30, "viabilidade": 0.25, "robustez": 0.25,
          "custo": 0.10, "velocidade": 0.10}


@dataclass
class Candidate:
    id: str
    title: str
    text: str
    decision: str = ""
    attacks: list[str] = field(default_factory=list)
    defenses: list[str] = field(default_factory=list)


@dataclass
class Verdict:
    judge: str
    scores: dict[str, float]          # critério -> 0..10
    fatal: str = ""                   # ataque fatal, se houver
    note: str = ""

    @property
    def total(self) -> float:
        total = 0.0
        for k, w in RUBRIC.items():
            v = self.scores.get(k, 0)
            if not math.isfinite(v) or not 0 <= v <= 10:
                raise ValueError(
                    f"score fora de 0..10 em {k}: {v} (juiz {self.judge})")
            total += v * w
        return round(total * 10, 2)


# Um juiz é qualquer callable: (candidato, contexto) -> Verdict.
# Pode ser regra determinística, modelo local ou chamada de API do usuário.
Judge = Callable[[Candidate, dict], Verdict]
# Um atacante/defensor: (candidato, oponente, contexto) -> texto.
Fighter = Callable[[Candidate, Candidate, dict], str]


def heuristic_judge(name: str = "heuristica", bias: float = 0.0) -> Judge:
    """Juiz determinístico offline, para rodar sem chave e para testes."""
    if not math.isfinite(bias):
        raise ValueError(f"bias não finito: {bias}")
    def judge(c: Candidate, ctx: dict) -> Verdict:
        gate = evidence_gate(c.text)
        base = 5.0 + min(2.0, len(c.text) / 600) + bias
        robust = base - (2.5 if gate["verdict"] == "DADO_FALTANTE" else
                         1.0 if gate["verdict"] == "FRACO" else 0.0)
        robust += min(1.5, 0.5 * len(c.defenses)) - min(1.5, 0.4 * len(c.attacks))
        clamp = lambda v: max(0.0, min(10.0, round(v, 2)))
        return Verdict(name, {"impacto": clamp(base + 0.5),
                              "viabilidade": clamp(base),
                              "robustez": clamp(robust),
                              "custo": clamp(11 - base),
                              "velocidade": clamp(base - 0.5)},
                       note=f"evidencia={gate['verdict']}")
    return judge


def divergence(verdicts: list[Verdict]) -> dict:
    totals = [v.total for v in verdicts]
    fatals = [v.fatal for v in verdicts if v.fatal]
    spread = round(max(totals) - min(totals), 2) if totals else 0.0
    return {"median": statistics.median(totals) if totals else 0.0,
            "spread": spread, "fatals": fatals,
            "veto": bool(fatals),
            "consensus": ("sem-juiz" if not totals else
                          "forte" if spread <= 5 and not fatals else
                          "fraco" if spread <= 15 else "divergente")}


def _panel(c: Candidate, judges: list[Judge], ctx: dict) -> dict:
    verdicts = [j(c, ctx) for j in judges]
    for v in verdicts:
        if not math.isfinite(v.total):
            raise ValueError(f"juiz {v.judge} devolveu score não finito")
    div = divergence(verdicts)
    gate = evidence_gate(c.text)
    score = div["median"]
    if div["veto"]:
        score = min(score, 40.0)  # fatal não zera a ideia, tira do pódio
    return {"id": c.id, "title": c.title, "score": round(score, 2),
            "evidence": gate["verdict"], "premise_frac": gate["premise_frac"],
            "divergence": div,
            "judges": [{"judge": v.judge, "total": v.total,
                        "fatal": v.fatal, "note": v.note} for v in verdicts]}


def bradley_terry(wins: dict[str, float], games: dict[str, int],
                  iters: int = 100) -> dict[str, float]:
    ids = list(games)
    if not ids:
        return {}
    rating = {i: 1.0 for i in ids}
    for _ in range(iters):
        new = {}
        for i in ids:
            denom = sum(games[j] / (rating[i] + rating[j])
                        for j in ids if j != i) or 1.0
            new[i] = max(1e-6, (wins.get(i, 0) + 0.5) / denom)
        rating = new
    top = max(rating.values()) or 1.0
    return {i: round(r / top, 4) for i, r in rating.items()}


class Arena:
    def __init__(self, task: str, judges: list[Judge] | None = None,
                 ledger: Ledger | None = None, mode: str = "explore"):
        self.task = task
        if judges is not None and not judges:
            raise ValueError("arena sem juiz não julga: passe ao menos um")
        if mode not in ("explore", "build", "execute"):
            raise ValueError(f"modo desconhecido: {mode}")
        self.judges = judges or [heuristic_judge("juiz-a"),
                                 heuristic_judge("juiz-b", 0.3),
                                 heuristic_judge("juiz-c", -0.3)]
        self.ledger = ledger
        self.mode = mode

    def run(self, candidates: list[Candidate],
            attacker: Fighter | None = None,
            defender: Fighter | None = None,
            recombine: Callable[[Candidate, Candidate], Candidate] | None = None,
            workers: int = 4) -> dict:
        ctx = {"task": self.task, "mode": self.mode}
        # cópia: rodar a arena não muta o candidato do chamador
        candidates = [Candidate(c.id, c.title, c.text, c.decision,
                                list(c.attacks), list(c.defenses))
                      for c in candidates]
        ids = [c.id for c in candidates]
        if len(set(ids)) != len(ids):
            raise ValueError("candidatos com id duplicado: id precisa ser único")
        # 1) ataque e defesa cruzados: cada um enfrenta o vizinho
        #    (candidato único não ataca a si mesmo)
        if (attacker or defender) and len(candidates) > 1:
            for i, c in enumerate(candidates):
                foe = candidates[(i + 1) % len(candidates)]
                if attacker:
                    c.attacks.append(attacker(foe, c, ctx))
                if defender:
                    c.defenses.append(defender(c, foe, ctx))
        # 2) painel em paralelo determinístico (ordem de saída fixa)
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            results = list(pool.map(lambda c: _panel(c, self.judges, ctx),
                                    candidates))
        results.sort(key=lambda r: (-r["score"], r["id"]))
        # 3) rating sobre o confronto implícito do placar
        # empate divide o ponto: mesmo score, mesmo rating
        wins = {}
        for r in results:
            wins[r["id"]] = sum(
                1.0 if r["score"] > o["score"] else
                0.5 if r["score"] == o["score"] else 0.0
                for o in results if o["id"] != r["id"])
        games = {r["id"]: max(1, len(results) - 1) for r in results}
        rating = bradley_terry(wins, games)
        for r in results:
            r["rating"] = rating[r["id"]]
        champ = results[0] if results else None
        # 4) recombinação campeão × vice: filho precisa vencer o pai
        child = None
        if recombine and len(results) >= 2:
            by_id = {c.id: c for c in candidates}
            kid = recombine(by_id[results[0]["id"]], by_id[results[1]["id"]])
            kid_panel = _panel(kid, self.judges, ctx)
            child = {**kid_panel, "text": kid.text,
                     "beats_champion": kid_panel["score"] > champ["score"]}
            if child["beats_champion"]:
                champ = {**kid_panel, "text": kid.text, "rating": None}
                results = [champ] + results
        # 5) saída honesta
        label = "OK"
        if champ and champ["divergence"]["veto"]:
            label = "VETADO"  # campeão com ataque fatal não é recomendação
        elif champ and champ["evidence"] == "DADO_FALTANTE":
            label = "DADO_FALTANTE"  # rotula, não bloqueia exploração
        out = {"task": self.task, "mode": self.mode, "label": label,
               "champion": champ, "ranking": results, "child": child,
               "facts": [f"{len(candidates)} candidatos, {len(self.judges)} juízes"],
               "hypotheses": ["placar é hipótese até o resultado real pontuar"],
               "recommendation": (champ["title"] if champ and label != "VETADO"
                                  else "nenhum: campeão vetado, corrigir antes"
                                  if champ else "sem candidato")}
        if self.ledger:
            self.ledger.append("arena_run", {
                "task": self.task, "label": label,
                "champion": champ["id"] if champ else None,
                "ranking": [(r["id"], r["score"]) for r in results]})
        return out


def run_arena(task: str, candidates: list[Candidate], **kw) -> dict:
    return Arena(task, ledger=kw.pop("ledger", None),
                 judges=kw.pop("judges", None),
                 mode=kw.pop("mode", "explore")).run(candidates, **kw)
