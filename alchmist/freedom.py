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
from difflib import get_close_matches

MODES = ("explore", "build", "execute")

# ação -> classe de risco
ACTION_RISK = {
    "read_local": "free", "write_local": "free", "run_tests": "free",
    "simulate": "free", "search_public": "free", "draft": "free",
    "install_package": "record", "write_outside_sandbox": "record",
    "network": "record",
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
    action = action.strip().lower() if isinstance(action, str) else ""
    if action not in ACTION_RISK:
        # Ação nova de verdade não é barrada por não estar numa lista:
        # explorar/testar pequeno é o padrão. Só o quase-erro de uma
        # ação dura (spend_monei) continua pedindo aprovação, para typo
        # não virar bypass de dinheiro/contato/segredo.
        hard = [a for a, r in ACTION_RISK.items()
                if r in ("approval", "never")]
        if get_close_matches(action, hard, n=1, cutoff=0.72):
            return Decision(action, mode, False, True,
                            "parece erro de digitação de ação dura: "
                            "confirme o nome ou peça aprovação do dono")
        if mode == "execute":
            return Decision(action, mode, False, True,
                            "ação nova em execute: aprovação no passo "
                            "que pode ser irreversível")
        return Decision(action, mode, True, False,
                        "ação nova permitida em exploração, rotulada "
                        "e registrada; evidência é selo, não trava")
    risk = ACTION_RISK[action]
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
        if mode not in MODES:
            raise ValueError(f"modo desconhecido: {mode}")
        declared = [p.strip().lower() for p in self.permissions]
        if self.network and "network" not in declared:
            declared.append("network")
        if self.writes_outside_sandbox and \
                "write_outside_sandbox" not in declared:
            declared.append("write_outside_sandbox")
        # Manifesto é opt-in: permissão livre ou com registro declarada
        # já nasce concedida. Só passo irreversível pede palavra do
        # dono, e se ele concedeu, entra. Trilho permanente nunca.
        never = [p for p in declared if ACTION_RISK.get(p) == "never"]
        approval = [p for p in declared
                    if ACTION_RISK.get(p) == "approval"
                    and p not in granted]
        unknown = [p for p in declared if p not in ACTION_RISK]
        return {"plugin": self.name,
                "allowed": not never and not approval,
                "missing_permissions": approval,
                "needs_owner_approval": approval,
                "never_permissions": never,
                "unknown_permissions": unknown,
                "auto_granted": [p for p in declared
                                 if ACTION_RISK.get(p) in
                                 ("free", "record")],
                "mode": mode}
