"""Portões de evidência e de especificação.

Regra da casa: número sem fonte não pontua como fato. Toda afirmação
numérica carrega uma etiqueta de procedência:

  [F:id] fonte externa identificada   [B] dado do briefing
  [C] conta mostrada                  [P] premissa assumida

Premissa não é proibida; premissa disfarçada de fato, sim. Acima de 50%
de números decisivos como premissa, a saída honesta é DADO_FALTANTE.
"""
from __future__ import annotations

import re

_NUMBER = re.compile(
    r"(?<![\w.])-?\d{1,3}(?:\.\d{3})+(?:,\d+)?"
    r"|(?<![\w.])-?\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?"
    r"\s*(?:%|R\$|US\$|x|dias?|h|kg|g|mb|gb)?", re.IGNORECASE)
_TAG = re.compile(r"\[(F:[^\]]+|B|C|P\d*)\]", re.IGNORECASE)


def classify_numbers(text: str) -> list[dict]:
    """Cada número do texto com a etiqueta que o acompanha (ou None)."""
    out = []
    # número dentro de etiqueta ([F:relatorio 2026]) não é afirmação;
    # ano solto também não é número decisivo
    tag_spans = [(t.start(), t.end()) for t in _TAG.finditer(text)]
    matches = [m for m in _NUMBER.finditer(text)
               if not any(a <= m.start() < b for a, b in tag_spans)
               and not re.fullmatch(r"(?:19|20)\d{2}", m.group(0).strip())]
    for i, m in enumerate(matches):
        # a etiqueta precisa vir antes do próximo número: número sem
        # etiqueta não rouba a etiqueta do vizinho
        stop = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        window = text[m.end():min(m.end() + 24, stop)]
        window = re.split(r"[.;\n]", window)[0]  # outra oração não vale
        tag = _TAG.search(window)
        if tag is None:  # etiqueta antes: "[C] receita 2000"
            before = text[max(0, m.start() - 24):m.start()]
            found = list(_TAG.finditer(re.split(r"[.;\n]", before)[-1]))
            tag = found[-1] if found else None
        out.append({"value": m.group(0).strip(),
                    "tag": (tag.group(1).upper() if tag else None),
                    "pos": m.start()})
    return out


def evidence_gate(text: str, max_premise_frac: float = 0.5) -> dict:
    """Avalia a procedência dos números de um candidato.

    Retorna frações por etiqueta, números sem etiqueta e o veredito:
    OK, FRACO (muita premissa) ou DADO_FALTANTE (sem base para decidir).
    """
    nums = classify_numbers(text)
    if not nums:
        return {"verdict": "OK", "numbers": 0, "premise_frac": 0.0,
                "untagged": [], "by_tag": {}}
    by_tag: dict[str, int] = {}
    untagged = []
    for n in nums:
        if n["tag"] is None:
            untagged.append(n["value"])
            by_tag["none"] = by_tag.get("none", 0) + 1
        else:
            key = "F" if n["tag"].startswith("F:") else n["tag"].rstrip("0123456789")
            by_tag[key] = by_tag.get(key, 0) + 1
    premise = by_tag.get("P", 0) + by_tag.get("none", 0)
    frac = premise / len(nums)
    if frac > max_premise_frac:
        verdict = "DADO_FALTANTE"
    elif frac > 0.25 or untagged:
        verdict = "FRACO"
    else:
        verdict = "OK"
    return {"verdict": verdict, "numbers": len(nums),
            "premise_frac": round(frac, 4), "untagged": untagged,
            "by_tag": by_tag}


_SPEC_FIELDS = {
    "objetivo": ("objetivo", "goal", "meta"),
    "escopo": ("escopo", "scope", "dentro"),
    "fora_de_escopo": ("fora de escopo", "fora:", "out of scope", "não entra"),
    "criterio_mensuravel": ("critério", "criterio", "aceite", "acceptance", "mede"),
    "riscos": ("risco", "risk", "pode dar errado"),
    "rollback": ("rollback", "reverter", "voltar atrás", "desfazer"),
    "premissas": ("premissa", "assumption", "vira se"),
}


def spec_gate(spec_text: str) -> dict:
    """Revisor fresco determinístico: a especificação está pronta para codar?

    Checa presença dos campos que evitam retrabalho. Não julga mérito,
    só completude estrutural. Retorna faltantes e veredito PRONTO/INCOMPLETO.
    """
    low = spec_text.lower()
    present, missing = [], []
    for field, needles in _SPEC_FIELDS.items():
        # palavra inteira: "metade" não é "meta", "dentro" solto não basta
        found = any(re.search(r"(?<![a-zà-ÿ])" + re.escape(n) +
                              r"s?(?![a-zà-ÿ])", low) for n in needles)
        (present if found else missing).append(field)
    # critério mensurável precisa de número ou comparação explícita
    if "criterio_mensuravel" in present and not re.search(r"\d|>|<|≥|≤", spec_text):
        present.remove("criterio_mensuravel")
        missing.append("criterio_mensuravel")
    return {"verdict": "PRONTO" if not missing else "INCOMPLETO",
            "present": present, "missing": missing}
