"""Compressão de contexto com fato protegido e cache exato.

Log e briefing repetitivo encolhem; linha com erro, número decisivo ou
marcador de fato nunca é descartada. Cache por hash do conteúdo:
repetição custa zero.
"""
from __future__ import annotations

import hashlib
import re
from collections import OrderedDict

_PROTECTED = re.compile(
    r"error|erro|fatal|fail|exception|traceback|DECISAO|DADO_FALTANTE|"
    r"\[F:|\[B\]|R\$|US\$|\d+(?:[.,]\d+)?\s*%", re.I)
_CACHE: OrderedDict[str, dict] = OrderedDict()
_CACHE_MAX = 128


def count_tokens(text: str) -> int:
    """Estimativa estável ~4 caracteres por token."""
    return max(1, (len(text) + 3) // 4) if text else 0


def pack_context(text: str, budget_tokens: int = 1200) -> dict:
    key = hashlib.sha256(text.encode()).hexdigest()
    if key in _CACHE:
        hit = dict(_CACHE[key])
        hit["cache_hit"] = True
        return hit
    lines = text.splitlines()
    seen: dict[str, int] = {}
    kept: list[str] = []
    for line in lines:
        norm = re.sub(r"\d+", "#", line.strip().lower())
        seen[norm] = seen.get(norm, 0) + 1
        if _PROTECTED.search(line) or seen[norm] <= 2:
            kept.append(line)
    packed = "\n".join(kept)
    # orçamento: corta do meio não protegido, preserva cabeça e fatos
    while count_tokens(packed) > budget_tokens and len(kept) > 4:
        for i in range(len(kept) // 2, len(kept)):
            if not _PROTECTED.search(kept[i]):
                del kept[i]
                break
        else:
            break
        packed = "\n".join(kept)
    result = {"text": packed, "tokens_before": count_tokens(text),
              "tokens_after": count_tokens(packed),
              "lines_before": len(lines), "lines_after": len(kept),
              "cache_hit": False}
    result["reduction"] = round(
        1 - result["tokens_after"] / max(1, result["tokens_before"]), 4)
    _CACHE[key] = result
    if len(_CACHE) > _CACHE_MAX:
        _CACHE.popitem(last=False)
    return dict(result)
