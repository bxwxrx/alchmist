"""Interface para motor privado opcional.

O Alchmist público define só o contrato: hipótese rotulada entra,
resumo redigido sai. Nenhum mecanismo, parâmetro, dado ou placar
sensível de um motor privado mora neste pacote. Quem tiver um motor
próprio aponta ``ALCHMIST_PRIVATE_ENGINE`` para um arquivo Python
fora do pacote, com uma classe ``Engine`` ou uma função
``create_engine()`` implementando ``submit_hypothesis`` e
``status_summary``. Sem a variável, o Alchmist roda completo sozinho.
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
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("hipótese vazia não entra")
        if self.seal not in SEALS:
            raise ValueError(f"selo desconhecido: {self.seal}")

    @property
    def id(self) -> str:
        raw = f"{self.origin}|{self.seal}|{self.source}|{self.text}".encode()
        return hashlib.sha256(raw).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {"id": self.id, **asdict(self)}


@runtime_checkable
class PrivateEngine(Protocol):
    """Contrato mínimo de um motor privado opcional."""

    def submit_hypothesis(self, hypothesis: Hypothesis) -> dict: ...

    def status_summary(self) -> dict: ...


_SAFE_MODES = frozenset({"shadow", "live", "off", "unknown"})


def _safe_value(key: str, value):
    """Valor que atravessa a fronteira é número, booleano ou rótulo curto
    conhecido. Texto livre do motor privado não vaza pela chave certa."""
    if key == "mode":
        return value if isinstance(value, str) and value in _SAFE_MODES \
            else "unknown"
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        return value if value == value and abs(value) != float("inf") \
            else None
    if isinstance(value, str) and len(value) <= 32 and \
            all(c.isalnum() or c in "_-.:/+" for c in value):
        return value
    return None


def redact_summary(summary: dict) -> dict:
    """Fronteira de saída: allowlist de chaves e de valores, recursiva."""
    out = {k: _safe_value(k, v) for k, v in summary.items()
           if k in SUMMARY_KEYS and k != "lanes"}
    lanes = summary.get("lanes")
    if isinstance(lanes, list):
        out["lanes"] = [
            {k: _safe_value(k, v) for k, v in lane.items()
             if k in _LANE_KEYS}
            for lane in lanes if isinstance(lane, dict)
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
    if Path(__file__).resolve().parent in path.resolve().parents:
        raise ValueError("motor privado fica fora do pacote público")
    factory = getattr(module, "create_engine", None)
    if callable(factory):
        engine = factory()
    elif hasattr(module, "Engine"):
        engine = module.Engine()
    else:
        raise TypeError("motor privado precisa de Engine ou create_engine()")
    if not (callable(getattr(engine, "submit_hypothesis", None))
            and callable(getattr(engine, "status_summary", None))):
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
                        "o Alchmist público roda completo sem ele"}
    summary = redact_summary(engine.status_summary())
    summary.pop("configured", None)  # quem configura é a fronteira
    return {"configured": True, **summary}
