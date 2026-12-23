"""Dado público brasileiro com cache e respeito à fonte.

Ouro da brasilapi/minha-receita/crt.sh: dado público oficial vira
insumo de decisão sem chave e sem coleta de pessoa. Só endpoint
público em allowlist, cache em disco e um pedido por vez.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from pathlib import Path

_ALLOWED = ("cep/v2/", "banks/v1", "feriados/v1/", "ibge/municipios/v1/")
_BASE = "https://brasilapi.com.br/api/"


def brasilapi(endpoint: str, cache_dir: str | Path = ".alchmist/cache",
              ttl_seconds: int = 86400) -> dict:
    if not endpoint.startswith(_ALLOWED):
        raise ValueError(f"endpoint fora da allowlist pública: {endpoint}")
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(endpoint.encode()).hexdigest()[:24]
    file = cache / f"{key}.json"
    if file.exists() and time.time() - file.stat().st_mtime < ttl_seconds:
        return {"source": "cache", "endpoint": endpoint,
                "data": json.loads(file.read_text(encoding="utf-8"))}
    request = urllib.request.Request(
        _BASE + endpoint, headers={"User-Agent": "alchmist-publicdata"})
    with urllib.request.urlopen(request, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return {"source": "brasilapi", "endpoint": endpoint, "data": data}
