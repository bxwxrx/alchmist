"""Camada de segurança pré-execução, opcional e chamável.

Não substitui salvaguarda de plataforma. Nega o destrutivo óbvio e o
acesso a segredo; permite trabalho legítimo. Em modo explore, comando
local reversível passa; o trilho permanente continua valendo.
"""
from __future__ import annotations

import re

_SECRET_PATH = (r"(?:\.env(?!\.example\b)|id_rsa|id_ed25519|\.ssh/|"
                r"\.aws/|\.gnupg/|credentials)")
_DENY = [
    # rm recursivo/forçado mirando raiz, home ou wildcard da raiz,
    # com ou sem sudo e em qualquer ordem de flags (-rf, -fr, -r -f)
    (r"\brm\b(?=[^|;&]*(?:\s-[a-z]*r|\s--recursive))"
     r"(?=[^|;&]*(?:\s-[a-z]*f|\s--force))"
     r"[^|;&]*\s(?:/|/\*|~|~/|\$HOME)(?:\s|$|/\*)",
     "remoção recursiva da raiz ou do home"),
    (r"\brm\b(?=[^|;&]*(?:\s-[a-z]*r|\s--recursive))"
     r"[^|;&]*\s(?:/|/\w|~|\$HOME|\.(?:\s|$|/))",
     "remoção recursiva de caminho amplo"),
    (r"\bfind\b[^|;&]*(?:-delete|-exec\s+rm)\b", "find apagando em massa"),
    (r"git\s+clean\b[^|;&]*-[a-z]*f", "git clean forçado"),
    (r"git\s+reset\s+--hard", "reset destrutivo"),
    (r"git\s+push\b[^|;&]*(?:--force(?:-with-lease)?\b|\s-f\b)",
     "push forçado"),
    # caminho de segredo em qualquer comando (menos .env.example)
    (_SECRET_PATH, "acesso a segredo"),
    (r"\bprintenv\b|\benv\s*(?:\||;|$)", "despejo de variáveis de ambiente"),
    (r"(?:curl|wget)[^|;]*\|\s*(?:sudo\s+)?"
     r"(?:ba|z|da)?sh\b|(?:curl|wget)[^|;]*\|\s*"
     r"(?:python3?|perl|ruby|node)\b",
     "script remoto direto no interpretador"),
    (r"\bmkfs\b|\bdd\s+.*of=/dev/", "destruição de disco"),
    (r"chmod\s+(?:-R\s+)?777\s+/(?:etc|usr|var|home|root)\b",
     "permissão total em caminho do sistema"),
    (r">\s*/dev/(?:sd|nvme|hd|disk)", "escrita direta em disco"),
]


def check_command(command: str) -> dict:
    for pattern, reason in _DENY:
        if re.search(pattern, command, re.I):
            return {"allowed": False, "reason": reason, "command": command}
    return {"allowed": True, "reason": "ok", "command": command}
