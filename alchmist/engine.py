"""Interface para motor privado opcional.

O Alchmist público define só o contrato: hipótese rotulada entra,
resumo redigido sai. Nenhum mecanismo, parâmetro, dado ou placar
sensível de um motor privado mora neste pacote. Quem tiver um motor
próprio aponta ``ALCHMIST_PRIVATE_ENGINE`` para um arquivo Python
fora do pacote, com uma classe ``Engine`` ou uma função
``create_engine()`` implementando ``submit_hypothesis`` e
``status_summary``. Sem a variável, o Alchmist roda completa sozinha.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Protocol, runtime_checkable

SEALS = ("OURO", "PRATA", "BRONZE", "HIPOTESE", "DADO_FALTANTE")

# Só estas chaves podem atravessar do motor privado para a camada
# pública. Qualquer outra chave é descartada na fronteira, mesmo que
# o motor a devolva por engano.
SUMMARY_KEYS = frozenset({
    "configured", "mode", "real_money", "order_capability",
    "signals", "refusals", "resolutions", "open_tickets",
    "resolved_result_r", "calibration_sample", "probability_status",
    "hypotheses_queued", "lanes", "updated_at",
})
_LANE_KEYS = frozenset({
    "mode", "signals", "refusals", "resolutions", "open_tickets",
    "resolved_result_r", "calibration_sample", "probability_status",
})


@dataclass(frozen=True)
class Hypothesis:
    """Hipótese nascida na Arena/intel, pronta para um motor privado.

    Carrega tese, selo de evidência e fonte. Não carrega parâmetro de
    execução: isso é assunto interno de cada motor.
    """

    text: str
    seal: str = "HIPOTESE"
    source: str = ""
    origin: str = "arena"
    ts: int = field(default_factory=lambda: int(time.time()))

    def __post_init__(self) -> None:
        if not self.text.strip():
            raise ValueError("hipótese vazia não entra")
        if self.seal not in SEALS:
            raise ValueError(f"selo desconhecido: {self.seal}")

    @property
    def id(self) -> str:
        raw = f"{self.origin}|{self.seal}|{self.text}".encode()
        return hashlib.sha256(raw).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {"id": self.id, **asdict(self)}


@runtime_checkable
class PrivateEngine(Protocol):
    """Contrato mínimo de um motor privado opcional."""

    def submit_hypothesis(self, hypothesis: Hypothesis) -> dict: ...

    def status_summary(self) -> dict: ...


def redact_summary(summary: dict) -> dict:
    """Fronteira de saída: allowlist de chaves, recursiva nas vias."""
    out = {k: v for k, v in summary.items() if k in SUMMARY_KEYS}
    if isinstance(out.get("lanes"), list):
        out["lanes"] = [
            {k: v for k, v in lane.items() if k in _LANE_KEYS}
            for lane in out["lanes"] if isinstance(lane, dict)
        ]
    return out


def load_private_engine(env_var: str = "ALCHMIST_PRIVATE_ENGINE"):
    """Carrega o motor privado apontado pelo dono, fora do pacote.

    Retorna None quando não configurado — o Alchmist público não
    depende dele para nada.
    """
    target = os.environ.get(env_var, "").strip()
    if not target:
        return None
    path = Path(target).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"motor privado não encontrado: {path}")
    spec = importlib.util.spec_from_file_location(
        "alchmist_private_engine", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"não consegui carregar o motor privado: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    factory = getattr(module, "create_engine", None)
    engine = factory() if callable(factory) else module.Engine()
    if not isinstance(engine, PrivateEngine):
        raise TypeError(
            "motor privado precisa de submit_hypothesis e status_summary")
    return engine


def engine_status(engine=None) -> dict:
    """Resumo público do motor privado, já redigido na fronteira."""
    if engine is None:
        engine = load_private_engine()
    if engine is None:
        return {"configured": False,
                "note": "motor privado opcional não configurado; "
                        "o Alchmist público roda completa sem ele"}
    return {"configured": True, **redact_summary(engine.status_summary())}
