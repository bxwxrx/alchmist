"""Guarda de ativo próprio: o trilho que transforma reconhecimento em defesa.

Mecanismo extraído das ferramentas de recon (subfinder, httpx, nuclei,
amass e família): descobrir superfície exposta. Aqui, qualquer sondagem
só mira ativo que o dono colocou na allowlist. Fora da lista, recusa
antes de qualquer rede. Truque de subdomínio, userinfo e porta não
enganam a guarda.
"""
from __future__ import annotations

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
        if any(c in raw for c in "#?@"):
            raise TargetRefused(f"alvo malformado: {target!r}")
        host = raw.split("/")[0]
        if host.startswith("[") and "]" in host:  # IPv6
            host = host[1:host.index("]")]
        else:
            host = host.split(":")[0]
    host = host.rstrip(".")
    try:  # IDN vira punycode dos dois lados da comparação
        host = host.encode("idna").decode("ascii")
    except (UnicodeError, ValueError):
        pass
    return host


def check_target(target: str, allowlist: list[str]) -> str:
    """Retorna o host normalizado se for ativo do dono; senão recusa."""
    if isinstance(allowlist, str) or not allowlist:
        raise TargetRefused("allowlist precisa ser lista de hosts do dono")
    host = normalize_target(target)
    if not host:
        raise TargetRefused(f"alvo recusado sem allowlist do dono: {target!r}")
    for pattern in allowlist:
        p = normalize_target(pattern) if "://" in pattern else \
            pattern.strip().lower().rstrip(".").split(":")[0]
        if p.startswith("*."):
            try:
                p = "*." + p[2:].encode("idna").decode("ascii")
            except (UnicodeError, ValueError):
                pass
        if host == p:
            return host
        # *.dominio casa subdomínio, nunca o domínio pelado nem vizinho.
        # Coringa solto ("*", "evil*") não entra: allowlist é nome exato
        # ou subdomínio do dono, nunca padrão que abra o mundo.
        if p.startswith("*.") and host.endswith(p[1:]) and host != p[2:]:
            return host
    raise TargetRefused(f"alvo fora da allowlist do dono: {host}")


def probe_own_asset(target: str, allowlist: list[str],
                    timeout: float = 5.0) -> dict:
    if timeout <= 0:
        raise ValueError("timeout precisa ser positivo")
    """Sondagem defensiva de ativo próprio: status e cabeçalhos de segurança.

    É o ouro do httpx/nuclei sem o scanner: conferir a própria casa.
    Só roda atrás da guarda. Não segue redirect para fora da allowlist.
    """
    host = check_target(target, allowlist)
    parsed = urlparse(target if "://" in target else f"https://{target}")
    scheme = (parsed.scheme or "https").lower()
    if scheme not in ("http", "https"):
        raise TargetRefused(f"esquema não sondado: {scheme}")
    try:
        port = parsed.port or (443 if scheme == "https" else 80)
    except ValueError as exc:
        raise TargetRefused(f"porta inválida no alvo: {target!r}") from exc
    declared_ports = {int(p.rsplit(":", 1)[1]) for p in allowlist
                      if isinstance(p, str) and p.rsplit(":", 1)[-1].isdigit()
                      and ":" in p}
    if port not in (80, 443) and port not in declared_ports:
        # porta exótica só se o dono declarar na allowlist (host:porta)
        raise TargetRefused(f"porta fora do padrão web: {port}")
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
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
