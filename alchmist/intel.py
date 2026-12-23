"""Estudo contínuo de estratégias, métodos e inteligência de mercado.

Estudo contínuo com critério: observação datada com fonte e selo entra, vira
hipótese rotulada, gera estratégias que disputam na Arena e o placar
cobra depois. Fonte pública ou consentida; coleta sem consentimento,
identidade falsa e engano ficam fora — força de verdade não precisa
disso e não queima nome nem conta.
"""
from __future__ import annotations

import time

from .core import Arena, Candidate
from .forge import forge_pipeline, forge_variants
from .truth import SourceRegistry, evidence_seal

SIGNAL_KINDS = ("preco", "demanda", "concorrente", "canal", "regulacao",
                "comportamento", "custo", "tecnologia")


class IntelFeed:
    """Observações de mercado com fonte, data e selo. Sem fonte, sem fato."""

    def __init__(self, registry: SourceRegistry | None = None):
        self.signals: list[dict] = []
        self.registry = registry or SourceRegistry()

    def observe(self, kind: str, text: str, source: str,
                source_content: str = "") -> dict:
        if not isinstance(source, str) or not isinstance(text, str):
            raise ValueError("sinal precisa de texto e fonte em texto")
        # Tipo novo entra rotulado; sinal sem fonte entra como
        # hipótese, nunca como fato. Lista de tipos é partida, não teto.
        if not text.strip():
            raise ValueError("sinal vazio não entra")
        seal = evidence_seal(text)["seal"]
        if not source.strip():
            seal = "HIPOTESE"
            source = "sem fonte declarada"
        elif seal == "OURO" and not source_content:
            # etiqueta [F:] escrita pelo autor não é fonte conferida:
            # OURO só com conteúdo pinado por hash
            seal = "PRATA"
        entry = {"kind": kind, "text": text, "source": source,
                 "ts": int(time.time()), "seal": seal}
        if source_content:
            entry["pin"] = self.registry.pin(
                f"{kind}:{len(self.signals)}", source_content, origin=source)
        self.signals.append(entry)
        return entry

    def fresh(self, max_age_seconds: int = 7 * 86400) -> list[dict]:
        if max_age_seconds < 0:
            raise ValueError("idade máxima negativa não faz sentido")
        now = int(time.time())
        return [s for s in self.signals if now - s["ts"] <= max_age_seconds]

    def briefing(self) -> dict:
        fresh = self.fresh()
        stale = len(self.signals) - len(fresh)
        stale_items = [s for s in self.signals if s not in fresh]
        by_kind: dict[str, int] = {}
        for s in fresh:
            by_kind[s["kind"]] = by_kind.get(s["kind"], 0) + 1
        return {"signals": len(fresh), "stale_signals": stale,
                "by_kind": by_kind,
                "facts": [s["text"] for s in fresh
                          if s["seal"] in ("OURO", "PRATA")],
                "hypotheses": [s["text"] for s in fresh
                               if s["seal"] not in ("OURO", "PRATA")],
                "stale": [{"text": s["text"], "seal": s["seal"],
                           "label": "velho: conferir antes de decidir"}
                          for s in stale_items]}


_STRATEGY_ANGLES = [
    ("preco", "mexer no preço com âncora verdadeira e teste A/B medido"),
    ("oferta", "empacotar oferta com bônus real e garantia honesta"),
    ("canal", "abrir canal novo onde o cliente já está, sem spam"),
    ("parceria", "parceiro traz cliente, margem dividida e registrada"),
    ("conteudo", "conteúdo que prova competência antes de vender"),
    ("urgencia-real", "prazo ou lote real, nunca escassez inventada"),
    ("recorrencia", "transformar compra única em assinatura útil"),
    ("premium", "subir posicionamento e preço com prova de valor"),
]


def generate_strategies(feed: IntelFeed, goal: str,
                        ledger=None) -> dict:
    """Estratégias nascidas dos sinais, disputadas na Arena com ataque/defesa."""
    brief = feed.briefing()
    context = " ".join(brief["facts"][:3]) or "sem fato forte ainda [P]"
    seeds = [Candidate(f"strat-{name}", f"Estratégia {name}",
                       f"Objetivo: {goal}. Método: {method}. "
                       f"Base: {context} "
                       f"Resultado esperado é hipótese [P] até o placar pontuar.")
             for name, method in _STRATEGY_ANGLES]
    variants = seeds + [v for s in seeds
                        for v in forge_variants(s, ["enxuto", "premium"])]
    pipe = forge_pipeline(variants)
    result = Arena(f"Estratégia: {goal}", ledger=ledger).run(
        pipe["finalists"],
        attacker=lambda foe, c, ctx: f"{foe.id}: onde essa estratégia quebra?",
        defender=lambda c, foe, ctx: f"{c.id}: teste barato e medição decidem",
        recombine=lambda a, b: Candidate(
            "strat-filho", f"{a.title} + {b.title}", a.text + " " + b.text))
    return {"goal": goal, "briefing": brief,
            "pipeline": {k: v for k, v in pipe.items() if k != "finalists"},
            "arena": result,
            "champion": result["champion"]["title"] if result["champion"] else None,
            "honesty": "estratégia é hipótese disputada, não garantia: "
                       "o placar contra resultado real decide"}
