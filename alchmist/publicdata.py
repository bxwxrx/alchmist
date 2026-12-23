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

_ALLOWED = ("cep/v2/", "banks/v1/", "feriados/v1/",
            "ibge/municipios/v1/")
_ALLOWED_EXACT = ("banks/v1",)
_BASE = "https://brasilapi.com.br/api/"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Allowlist vale para a viagem inteira: redirect não sai daqui."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError(f"redirect recusado para fora da allowlist: "
                         f"{newurl.split('?')[0]}")


def brasilapi(endpoint: str, cache_dir: str | Path = ".alchmist/cache",
              ttl_seconds: int = 86400) -> dict:
    if ttl_seconds < 0:
        raise ValueError("ttl negativo não faz sentido")
    if not (endpoint.startswith(_ALLOWED) or endpoint in _ALLOWED_EXACT) \
            or ".." in endpoint or not endpoint.isascii() \
            or not all(c.isalnum() or c in "/-_" for c in endpoint):
        raise ValueError(f"endpoint fora da allowlist pública: {endpoint}")
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(endpoint.encode()).hexdigest()[:24]
    file = cache / f"{key}.json"
    if file.exists() and not file.is_symlink():
        age = time.time() - file.stat().st_mtime
        if 0 <= age < ttl_seconds:
            try:
                return {"source": "cache", "endpoint": endpoint,
                        "data": json.loads(
                            file.read_text(encoding="utf-8"))}
            except (json.JSONDecodeError, UnicodeDecodeError):
                pass  # cache corrompido: busca de novo, não quebra
    request = urllib.request.Request(
        _BASE + endpoint, headers={"User-Agent": "alchmist-publicdata"})
    opener = urllib.request.build_opener(_NoRedirect)
    with opener.open(request, timeout=15) as resp:
        raw = resp.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("resposta grande demais para dado público")
        data = json.loads(raw.decode("utf-8"))
    if not file.is_symlink():
        tmp = file.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False),
                       encoding="utf-8")
        tmp.replace(file)  # atômico, sem seguir symlink plantado
    return {"source": "brasilapi", "endpoint": endpoint, "data": data}
