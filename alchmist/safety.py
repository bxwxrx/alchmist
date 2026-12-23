"""Camada de segurança pré-execução, opcional e chamável.

Não substitui salvaguarda de plataforma. Nega o destrutivo óbvio e o
acesso a segredo; permite trabalho legítimo. Em modo explore, comando
local reversível passa; o trilho permanente continua valendo.
"""
from __future__ import annotations

import re

_DENY = [
    (r"\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+/(?:\s|$)", "remoção recursiva da raiz"),
    (r"\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+~(?:\s|$|/)", "remoção recursiva do home"),
    (r"git\s+reset\s+--hard", "reset destrutivo"),
    (r"git\s+push\b.*--force", "push forçado"),
    (r"(cat|less|more|head|tail|cp|scp)\s+[^|;]*(\.env\b|id_rsa|id_ed25519|\.ssh/|\.aws/)",
     "leitura de segredo"),
    (r"curl[^|;]*\|\s*(ba)?sh\b", "script remoto direto no shell"),
    (r"\bmkfs\b|\bdd\s+.*of=/dev/", "destruição de disco"),
    (r"chmod\s+-R\s+777\s+/", "permissão total na raiz"),
]


def check_command(command: str) -> dict:
    for pattern, reason in _DENY:
        if re.search(pattern, command):
            return {"allowed": False, "reason": reason, "command": command}
    return {"allowed": True, "reason": "ok", "command": command}
