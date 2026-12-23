"""Interface do motor privado opcional: contrato e fronteira."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from alchmist.engine import (Hypothesis, engine_status,
                             load_private_engine, redact_summary)


def test_hypothesis_validates_and_hashes():
    h = Hypothesis("demanda sobe no canal X", seal="PRATA", source="fonte")
    assert len(h.id) == 16
    assert h.to_dict()["seal"] == "PRATA"
    for bad in (lambda: Hypothesis("  "),
                lambda: Hypothesis("ok", seal="CERTEZA")):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("hipótese inválida passou")


def test_redact_summary_is_allowlist():
    raw = {"mode": "shadow", "signals": 3, "secret_param": 42,
           "lanes": [{"mode": "shadow", "open_tickets": 1,
                      "entry_price": 100.0}]}
    out = redact_summary(raw)
    assert out == {"mode": "shadow", "signals": 3,
                   "lanes": [{"mode": "shadow", "open_tickets": 1}]}


def test_engine_status_without_private_engine():
    old = os.environ.pop("ALCHMIST_PRIVATE_ENGINE", None)
    try:
        assert load_private_engine() is None
        assert engine_status()["configured"] is False
    finally:
        if old is not None:
            os.environ["ALCHMIST_PRIVATE_ENGINE"] = old


def test_load_private_engine_from_outside_file(tmp_path):
    mod = tmp_path / "meu_motor.py"
    mod.write_text(
        "class Engine:\n"
        "    def submit_hypothesis(self, h):\n"
        "        return {'queued': h.id}\n"
        "    def status_summary(self):\n"
        "        return {'mode': 'shadow', 'signals': 1, 'edge': 'x'}\n",
        encoding="utf-8")
    os.environ["ALCHMIST_PRIVATE_ENGINE"] = str(mod)
    try:
        engine = load_private_engine()
        out = engine.submit_hypothesis(Hypothesis("tese de teste"))
        assert len(out["queued"]) == 16
        status = engine_status(engine)
        assert status["configured"] is True
        assert status["signals"] == 1
        assert "edge" not in status  # fronteira redige o que não é público
    finally:
        del os.environ["ALCHMIST_PRIVATE_ENGINE"]
