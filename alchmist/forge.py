"""Forja: eficiência de criação. Gerar muito, julgar pouco, sem perder o ouro.

Mecanismos extraídos: fuzzing (ffuf/feroxbuster geram variação em massa),
mineração com aluguel de complexidade e poda por dominância. A forja
gera variantes determinísticas de uma semente, deduplica por
similaridade, poda candidato dominado em todas as frentes baratas e só
então gasta juiz — que é a parte cara, humana ou de modelo.
"""
from __future__ import annotations

import re

from .core import Candidate
from .evidence import evidence_gate

_WORD = re.compile(r"[a-zà-ÿ0-9]+", re.IGNORECASE)


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _WORD.findall(text)}


def similarity(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta and not tb:
        return 1.0
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def dedupe(candidates: list[Candidate], threshold: float = 0.93) -> list[Candidate]:
    """Remove quase-duplicado mantendo o primeiro. Ordem estável."""
    if not 0 <= threshold <= 1:
        raise ValueError(f"threshold fora de 0..1: {threshold}")
    kept: list[Candidate] = []
    for c in candidates:
        if all(similarity(c.text, k.text) < threshold for k in kept):
            kept.append(c)
    return kept


def cheap_features(c: Candidate) -> dict:
    """Frentes baratas, sem juiz: evidência, tamanho útil, defesa, ataque."""
    gate = evidence_gate(c.text)
    return {
        "evidence": 1.0 - gate["premise_frac"],
        "substance": min(1.0, len(c.text) / 800),
        "defense": min(1.0, 0.34 * len(c.defenses)),
        "attack_resistance": max(0.0, 1.0 - 0.25 * len(c.attacks)),
    }


def pareto_prune(candidates: list[Candidate]) -> list[Candidate]:
    """Fora quem é dominado em TODAS as frentes por outro candidato."""
    seen: dict[str, int] = {}
    for c in candidates:
        seen[c.id] = seen.get(c.id, 0) + 1
        if seen[c.id] > 1:
            c.id = f"{c.id}#{seen[c.id]}"
    feats = {c.id: cheap_features(c) for c in candidates}
    kept = []
    for c in candidates:
        dominated = False
        for other in candidates:
            if other.id == c.id:
                continue
            fo, fc = feats[other.id], feats[c.id]
            # dominância precisa ser material, não ruído de tamanho:
            # diversidade de ângulo vale mais que poda agressiva
            if (all(fo[k] >= fc[k] - 0.01 for k in fc)
                    and any(fo[k] > fc[k] + 0.05 for k in fc)):
                dominated = True
                break
        if not dominated:
            kept.append(c)
    return kept or candidates[:1]


_MUTATIONS = [
    ("enxuto", " Versão enxuta: começar pelo menor teste reversível."),
    ("premium", " Versão premium: preço alto, prova de valor antes da escala."),
    ("canal-direto", " Versão canal direto: vender sem intermediário."),
    ("parceria", " Versão parceria: outro traz o cliente, margem dividida."),
    ("assinatura", " Versão assinatura: receita recorrente mensal."),
    ("lote", " Versão lote fechado: quantidade limitada, caixa antecipado."),
    ("servico", " Versão serviço: vender a execução, não o produto."),
    ("digital", " Versão digital: entrega sem estoque nem frete."),
]


def forge_variants(seed: Candidate, angles: list[str] | None = None) -> list[Candidate]:
    """Variantes determinísticas da semente, uma por ângulo de ataque."""
    if angles is None:
        chosen = _MUTATIONS
    else:
        known = dict(_MUTATIONS)
        # Ângulo novo do dono entra como variante própria: lista de
        # ângulos conhecidos é ponto de partida, não teto de criação.
        chosen = [(a, known.get(
            a, f" Versão {a}: ângulo novo, testar pequeno e medir."))
            for a in angles]
    return [Candidate(f"{seed.id}-{name}", f"{seed.title} ({name})",
                      seed.text + suffix, seed.decision,
                      list(seed.attacks), list(seed.defenses))
            for name, suffix in chosen]


def forge_pipeline(candidates: list[Candidate],
                   judge_budget: int | None = None) -> dict:
    """Gerar -> deduplicar -> podar -> julgar.

    Sem orçamento explícito, todos os não dominados vão ao juiz:
    teto artificial de finalistas cortava ideia antes da prova.
    Com orçamento, finalista é escolhido por força barata, não pela
    ordem em que nasceu.
    """
    if judge_budget is not None and judge_budget < 0:
        raise ValueError("judge_budget não pode ser negativo")
    before = len(candidates)
    deduped = dedupe(candidates)
    pruned = pareto_prune(deduped)
    if judge_budget is None:
        finalists = pruned
    else:
        ranked = sorted(
            pruned,
            key=lambda c: -sum(cheap_features(c).values()))
        finalists = ranked[:judge_budget]
    return {"generated": before, "after_dedupe": len(deduped),
            "after_pareto": len(pruned), "finalists": finalists,
            "judge_calls_saved": before - len(finalists),
            "saving_frac": round(1 - len(finalists) / max(1, before), 4)}
