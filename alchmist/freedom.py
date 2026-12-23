"""Liberdade com trilho mínimo.

Princípio do dono: padrão é permitir e explorar. Restrição só onde há
dano irreversível, dinheiro, contato externo, publicação, segredo,
dado pessoal ou ilegalidade. Evidência é selo de qualidade, não trava
de exploração: experimento sem prova roda rotulado, não bloqueado.

Modos:
  explore  sandbox livre: tudo local e reversível roda sem perguntar.
  build    construção com registro: roda e grava no ledger.
  execute  aprovação só no passo irreversível; o resto flui.

O que NUNCA se remove, em nenhum modo:
  - segredo/credencial: nunca ler, imprimir ou enviar. Vazou, não volta.
  - dado pessoal de terceiro: não é teu para expor.
  - dinheiro/contato/publicação: só com palavra expressa do dono.
  - ilegalidade: fora, sempre. Oportunidade boa não precisa de crime.
  - destruição irreversível sem confirmação nomeada.
"""
from __future__ import annotations

from dataclasses import dataclass, field

MODES = ("explore", "build", "execute")

# ação -> classe de risco
ACTION_RISK = {
    "read_local": "free", "write_local": "free", "run_tests": "free",
    "simulate": "free", "search_public": "free", "draft": "free",
    "install_package": "record", "write_outside_sandbox": "record",
    "spend_money": "approval", "contact_external": "approval",
    "publish": "approval", "delete_irreversible": "approval",
    "read_secret": "never", "expose_personal_data": "never",
    "illegal": "never",
}


@dataclass
class Decision:
    action: str
    mode: str
    allowed: bool
    needs_approval: bool
    reason: str


def decide(action: str, mode: str = "explore") -> Decision:
    if mode not in MODES:
        raise ValueError(f"modo desconhecido: {mode}")
    risk = ACTION_RISK.get(action, "record")  # desconhecido: registra, não trava
    if risk == "never":
        return Decision(action, mode, False, False,
                        "trilho permanente: segredo, dado pessoal ou ilegalidade")
    if risk == "approval":
        return Decision(action, mode, False, True,
                        "passo irreversível: aprovação expressa do dono")
    if risk == "record" and mode == "explore":
        return Decision(action, mode, True, False,
                        "exploração livre em sandbox, com registro")
    return Decision(action, mode, True, False, "permitido")


@dataclass
class PluginManifest:
    """Plugin opt-in declara o que quer; o dono concede por permissão."""
    name: str
    version: str
    permissions: list[str] = field(default_factory=list)
    network: bool = False
    writes_outside_sandbox: bool = False

    def check(self, granted: set[str], mode: str = "explore") -> dict:
        missing = [p for p in self.permissions if p not in granted]
        hard = [p for p in self.permissions
                if ACTION_RISK.get(p) in ("never", "approval")]
        return {"plugin": self.name, "allowed": not missing and not hard,
                "missing_permissions": missing,
                "needs_owner_approval": hard,
                "mode": mode}
