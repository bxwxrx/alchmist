import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alchmist import (
    Candidate,
    Ledger,
    Memory,
    check_command,
    evidence_gate,
    pack_context,
    run_arena,
    spec_gate,
)
from alchmist.core import Verdict, divergence, heuristic_judge
from alchmist.freedom import PluginManifest, decide


def test_evidence_gate_labels():
    assert evidence_gate("receita 2000 [C], custo 300 [B]")["verdict"] == "OK"
    assert evidence_gate("30 pedidos [P], margem 60% [P]")["verdict"] == "DADO_FALTANTE"
    assert evidence_gate("sem número aqui")["verdict"] == "OK"


def test_spec_gate():
    ok = ("Objetivo: x. Escopo: y. Fora de escopo: z. Critério: 10 vendas. "
          "Riscos: r. Rollback: voltar. Premissas: p, vira se cair.")
    assert spec_gate(ok)["verdict"] == "PRONTO"
    assert spec_gate("faz aí")["verdict"] == "INCOMPLETO"


def test_arena_end_to_end(tmp_path):
    led = Ledger(tmp_path / "l.jsonl")
    out = run_arena("t", [Candidate("a", "A", "10 [C] 20 [B]"),
                          Candidate("b", "B", "10 [P] 20 [P]")], ledger=led)
    assert out["champion"]["id"] == "a"
    assert led.verify()["ok"]


def test_fatal_veto():
    v = [Verdict("j1", {"impacto": 9, "viabilidade": 9, "robustez": 9,
                        "custo": 9, "velocidade": 9}),
         Verdict("j2", {"impacto": 9, "viabilidade": 9, "robustez": 9,
                        "custo": 9, "velocidade": 9}, fatal="quebra a lei")]
    d = divergence(v)
    assert d["veto"] and d["fatals"] == ["quebra a lei"]


def test_ledger_tamper_detected(tmp_path):
    p = tmp_path / "l.jsonl"
    led = Ledger(p)
    led.append("x", {"v": 1})
    led.append("x", {"v": 2})
    lines = p.read_text().splitlines()
    row = json.loads(lines[0]); row["payload"]["v"] = 999
    p.write_text(json.dumps(row) + "\n" + lines[1] + "\n")
    assert Ledger(p).verify()["ok"] is False


def test_scoreboard_vs_baseline(tmp_path):
    led = Ledger(tmp_path / "l.jsonl")
    led.predict("d", "vendas", 120, 80, "2020-01-01")
    led.resolve("d", "vendas", 131)
    board = led.scoreboard()
    assert board["scored"] == 1 and board["wins_vs_baseline"] == 1
    assert board["verdict"] == "DADO_FALTANTE"  # menos de 10: sem prova ainda


def test_pack_protects_facts_and_caches():
    log = "\n".join(["linha comum de log"] * 400 + ["ERROR fatal aqui 42%"])
    out = pack_context(log)
    assert "ERROR fatal" in out["text"]
    assert out["reduction"] > 0.9
    assert pack_context(log)["cache_hit"] is True


def test_memory_recall():
    m = Memory()
    m.remember("grillz de prata com banho rosé", "decisao")
    m.remember("cardápio de cupim e frango", "decisao")
    hits = m.recall("prata rosé")
    assert hits and "grillz" in hits[0]["text"]


def test_safety():
    assert not check_command("rm -rf /")["allowed"]
    assert not check_command("cat ~/.env")["allowed"]
    assert check_command("python3 -m pytest -q")["allowed"]


def test_freedom_modes():
    assert decide("simulate", "explore").allowed
    assert decide("install_package", "explore").allowed
    d = decide("spend_money", "execute")
    assert not d.allowed and d.needs_approval
    assert not decide("read_secret", "explore").allowed
    assert not decide("illegal", "build").allowed
    assert decide("contact_external", "explore").needs_approval


def test_plugin_manifest():
    p = PluginManifest("plug", "1.0", ["read_local", "search_public"])
    assert p.check(set())["allowed"]  # livre declarado nasce concedido
    hard = PluginManifest("plug2", "1.0", ["publish"])
    assert hard.check(set())["needs_owner_approval"] == ["publish"]
    assert hard.check({"publish"})["allowed"]  # dono concedeu, entra


def test_heuristic_judge_offline():
    v = heuristic_judge()(Candidate("a", "A", "10 [C]"), {})
    assert 0 <= v.total <= 100
