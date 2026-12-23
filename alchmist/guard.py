"""Guarda de ativo próprio: o trilho que transforma reconhecimento em defesa.

Mecanismo extraído das ferramentas de recon (subfinder, httpx, nuclei,
amass e família): descobrir superfície exposta. Aqui, qualquer sondagem
só mira ativo que o dono colocou na allowlist. Fora da lista, recusa
antes de qualquer rede. Truque de subdomínio, userinfo e porta não
enganam a guarda.
"""
from __future__ import annotations

import fnmatch
import http.client
import ssl
from urllib.parse import urlparse


class TargetRefused(Exception):
    """Alvo fora da allowlist do dono: recusado antes de rodar."""


def normalize_target(target: str) -> str:
    raw = target.strip().lower()
    if "://" in raw:
        host = urlparse(raw).hostname or ""
    else:
        host = raw.split("/")[0].split("@")[-1].split(":")[0]
    return host.rstrip(".")


def check_target(target: str, allowlist: list[str]) -> str:
    """Retorna o host normalizado se for ativo do dono; senão recusa."""
    host = normalize_target(target)
    if not host or not allowlist:
        raise TargetRefused(f"alvo recusado sem allowlist do dono: {target!r}")
    for pattern in allowlist:
        p = pattern.strip().lower().rstrip(".")
        if host == p:
            return host
        # *.dominio casa subdomínio, nunca o domínio pelado nem vizinho
        if p.startswith("*.") and host.endswith(p[1:]) and host != p[2:]:
            return host
        if "*" in p and fnmatch.fnmatch(host, p):
            return host
    raise TargetRefused(f"alvo fora da allowlist do dono: {host}")


def probe_own_asset(target: str, allowlist: list[str],
                    timeout: float = 5.0) -> dict:
    """Sondagem defensiva de ativo próprio: status e cabeçalhos de segurança.

    É o ouro do httpx/nuclei sem o scanner: conferir a própria casa.
    Só roda atrás da guarda. Não segue redirect para fora da allowlist.
    """
    host = check_target(target, allowlist)
    parsed = urlparse(target if "://" in target else f"https://{target}")
    scheme = parsed.scheme or "https"
    port = parsed.port or (443 if scheme == "https" else 80)
    path = parsed.path or "/"
    if scheme == "https":
        conn = http.client.HTTPSConnection(
            host, port, timeout=timeout, context=ssl.create_default_context())
    else:
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request("HEAD", path, headers={"User-Agent": "alchmist-guard"})
        resp = conn.getresponse()
        headers = {k.lower(): v for k, v in resp.getheaders()}
        resp.read()
    finally:
        conn.close()
    wanted = ["strict-transport-security", "content-security-policy",
              "x-content-type-options", "x-frame-options",
              "referrer-policy", "permissions-policy"]
    present = [h for h in wanted if h in headers]
    return {"host": host, "status": resp.status, "scheme": scheme,
            "security_headers_present": present,
            "security_headers_missing": [h for h in wanted if h not in headers],
            "server": headers.get("server", "")}
