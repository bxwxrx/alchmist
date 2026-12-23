"""Verdade com recibo: selo de evidência, fonte pinada e contradição.

Mecanismos extraídos da lista ofensiva e virados para dentro:
- crt.sh/RDAP/urlscan: fonte pública com identidade e data -> aqui, toda
  fonte ganha registro com hash do conteúdo e data; se a fonte mudar,
  o hash denuncia.
- scanner de falha: apontar o furo exato -> aqui, número decisivo sem
  etiqueta e contradição numérica são apontados linha a linha.
- inteligência de exposição: o que o mundo enxerga -> selo público do
  candidato: quanto dele é fato, conta, briefing ou premissa.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

from .evidence import classify_numbers, evidence_gate

SEALS = ("OURO", "PRATA", "BRONZE", "HIPOTESE", "DADO_FALTANTE")


def evidence_seal(text: str) -> dict:
    """Selo de qualidade da evidência. Não bloqueia; classifica."""
    gate = evidence_gate(text)
    nums = classify_numbers(text)
    by = gate["by_tag"]
    total = max(1, gate["numbers"])
    fact_frac = (by.get("F", 0) + by.get("C", 0)) / total
    if gate["numbers"] == 0:
        seal = "HIPOTESE"  # sem número, não há evidência para selar
    elif gate["verdict"] == "DADO_FALTANTE":
        seal = "DADO_FALTANTE"
    elif fact_frac >= 0.75 and not gate["untagged"]:
        seal = "OURO"
    elif fact_frac >= 0.5 and gate["premise_frac"] < 0.5:
        seal = "PRATA"
    elif gate["premise_frac"] <= 0.5:
        seal = "BRONZE"
    else:
        seal = "HIPOTESE"
    return {"seal": seal, "numbers": gate["numbers"], "by_tag": by,
            "fact_frac": round(fact_frac, 4),
            "premise_frac": gate["premise_frac"],
            "untagged": gate["untagged"],
            "decisive_untagged": [n["value"] for n in nums
                                  if n["tag"] is None][:10]}


class SourceRegistry:
    """Registro de fontes pinadas por hash. Fonte que muda, denuncia."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else None
        self.sources: dict[str, dict] = {}
        if self.path and self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"registro de fontes corrompido: {self.path}") from exc
            if not isinstance(loaded, dict):
                raise ValueError(f"registro de fontes inválido: {self.path}")
            self.sources = loaded

    def _save(self) -> None:
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.sources, ensure_ascii=False,
                                      indent=2), encoding="utf-8")
            tmp.replace(self.path)  # escrita atômica

    def pin(self, source_id: str, content: str, origin: str = "") -> dict:
        digest = hashlib.sha256(content.encode()).hexdigest()
        existing = self.sources.get(source_id)
        if existing and existing["sha256"] != digest:
            raise ValueError(
                f"fonte {source_id!r} já pinada com outro conteúdo: "
                "use um id novo para a versão nova")
        entry = {"id": source_id, "sha256": digest, "origin": origin,
                 "pinned_at": int(time.time()), "bytes": len(content.encode())}
        self.sources[source_id] = entry
        self._save()
        return entry

    def verify(self, source_id: str, content: str) -> dict:
        entry = self.sources.get(source_id)
        if not entry:
            return {"id": source_id, "ok": False, "reason": "fonte não pinada"}
        digest = hashlib.sha256(content.encode()).hexdigest()
        ok = digest == entry["sha256"]
        return {"id": source_id, "ok": ok,
                "reason": "conteúdo idêntico ao pinado" if ok
                else "FONTE MUDOU desde o pin"}


_CLAIM = re.compile(
    r"(?P<metric>[a-zà-ÿ][a-zà-ÿ ]{2,30}?)\s*(?:de|=|:|é)\s*"
    r"(?P<value>\d+(?:[.,]\d+)?)\s*(?P<unit>%|R\$|US\$|x|dias?|h|kg)?", re.IGNORECASE)


def find_contradictions(text: str) -> list[dict]:
    """Mesma métrica com valores diferentes no mesmo texto = contradição."""
    seen: dict[str, set[str]] = {}
    for m in _CLAIM.finditer(text):
        metric = re.sub(r"\s+", " ", m.group("metric").strip().lower())
        metric = re.sub(r"^(?:a|o|as|os|um|uma)\s+", "", metric)
        key = metric + "|" + (m.group("unit") or "")
        numero = float(m.group("value").replace(",", "."))
        seen.setdefault(key, set()).add(
            str(int(numero)) if numero == int(numero) else str(numero))
    return [{"metric": k.split("|")[0], "unit": k.split("|")[1],
             "values": sorted(v)} for k, v in seen.items() if len(v) > 1]


def truth_report(text: str) -> dict:
    """Relatório de verdade de um candidato/texto, fato separado de hipótese."""
    seal = evidence_seal(text)
    contradictions = find_contradictions(text)
    return {"seal": seal["seal"], "evidence": seal,
            "contradictions": contradictions,
            "facts": [f"{seal['numbers']} números, "
                      f"{seal['fact_frac']:.0%} com fonte ou conta"],
            "hypotheses": ([f"{len(seal['untagged'])} números sem etiqueta"]
                           if seal["untagged"] else []),
            "verdict": ("CONTRADICAO" if contradictions else seal["seal"])}
