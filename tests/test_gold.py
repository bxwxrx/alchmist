"""Testes do ouro extraído: guarda, verdade, auditoria, forja, cofre, império."""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alchmist.audit import audit_package, clean_metadata, inspect_metadata, scan_text
from alchmist.core import Candidate
from alchmist.empire import create_from_zero, empire_demo, read_business, recovery_plan
from alchmist.forge import dedupe, forge_pipeline, forge_variants
from alchmist.guard import TargetRefused, check_target, probe_own_asset
from alchmist.ledger import Ledger
from alchmist.truth import SourceRegistry, evidence_seal, find_contradictions
from alchmist.vault import restore, snapshot, verify_vault


def test_guard_own_passes_third_refused():
    allow = ["*.exemplo.com.br", "localhost"]
    assert check_target("https://loja.exemplo.com.br/x", allow) == "loja.exemplo.com.br"
    for bad in ["google.com", "exemplo.com.br.evil.com", "evil-exemplo.com.br",
                "https://usuario" + chr(64) + "evil.com/", ""]:
        try:
            check_target(bad, allow)
            raise AssertionError(bad)
        except TargetRefused:
            pass


def test_guard_probe_local_server():
    import http.server
    import threading

    class H(http.server.BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.send_response(200)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()

        def log_message(self, *a):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        out = probe_own_asset(f"http://127.0.0.1:{server.server_port}/",
                              [f"127.0.0.1:{server.server_port}"])
        assert out["status"] == 200
        assert "x-content-type-options" in out["security_headers_present"]
        assert "content-security-policy" in out["security_headers_missing"]
    finally:
        server.shutdown()


def test_evidence_seal_levels():
    assert evidence_seal("vendeu 10 [F:loja] margem 60% [C]")["seal"] == "OURO"
    assert evidence_seal("talvez 100 [P] ou 200 [P] ou 300")["seal"] == "DADO_FALTANTE"


def test_source_registry_detects_change(tmp_path):
    reg = SourceRegistry(tmp_path / "sources.json")
    reg.pin("preco", "custa 10", origin="catalogo")
    assert reg.verify("preco", "custa 10")["ok"]
    assert not reg.verify("preco", "custa 12")["ok"]


def test_contradictions():
    out = find_contradictions("margem de 60% no plano, margem de 40% no real")
    assert out and out[0]["values"] == ["40", "60"]


def test_scan_text_redacts_and_catches():
    fake = "ghp_" + "x7K9" * 10
    findings = scan_text(f'token = "{fake}"\ncontato a' + chr(64) + "b.com.br\n", "x.py")
    kinds = {f["kind"] for f in findings}
    assert "github_token" in kinds and "email" in kinds
    assert fake not in str(findings)  # nunca imprime o valor


def _png_with_text() -> bytes:
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"tEXt", b"Comment\x00segredo-de-local")
            + chunk(b"IDAT", zlib.compress(b"\x00\x00\x00\x00"))
            + chunk(b"IEND", b""))


def test_metadata_inspect_and_clean_png():
    data = _png_with_text()
    assert "text_chunk" in inspect_metadata(data)["metadata"]
    cleaned = clean_metadata(data)
    assert inspect_metadata(cleaned)["metadata"] == []
    assert len(cleaned) < len(data)


def test_metadata_clean_jpeg():
    # JPEG sintético: SOI + APP0 + APP1 Exif + SOS + dados + EOI
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00" + b"\x00" * 9
    exif = b"Exif\x00\x00" + b"GPS" + b"\x00" * 20
    app1 = b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif
    sos = b"\xff\xda" + struct.pack(">H", 8) + b"\x01\x01\x00\x00\x3f\x00"
    data = b"\xff\xd8" + app0 + app1 + sos + b"\x11\x22\xff\xd9"
    assert "exif" in inspect_metadata(data)["metadata"]
    cleaned = clean_metadata(data)
    assert inspect_metadata(cleaned)["metadata"] == []
    assert b"JFIF" in cleaned and b"GPS" not in cleaned


def test_audit_package(tmp_path):
    (tmp_path / "ok.py").write_text("x = 1\n")
    assert audit_package(tmp_path)["clean"]
    (tmp_path / "bad.py").write_text('k = "sk-' + "a1B2" * 8 + '"\n')
    out = audit_package(tmp_path)
    assert not out["clean"] and out["secrets"]


def test_forge_pipeline_saves_judges():
    seed = Candidate("s", "Ideia", "Oferta com margem 60% [P] e teste barato [P].")
    variants = [seed] + forge_variants(seed)
    pipe = forge_pipeline(variants, judge_budget=4)
    assert len(pipe["finalists"]) <= 4
    assert pipe["judge_calls_saved"] >= 4
    dup = dedupe([seed, Candidate("s2", "Ideia", seed.text)])
    assert len(dup) == 1


def test_vault_snapshot_restore_dedupe(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.txt").write_text("mesmo conteudo")
    (src / "b.txt").write_text("mesmo conteudo")
    (src / "c.txt").write_text("outro")
    vault = tmp_path / "vault"
    snap = snapshot(src, vault)
    assert snap["files"] == 3 and snap["deduped"] == 1
    dest = tmp_path / "dest"
    out = restore(vault, snap["snapshot"], dest)
    assert out["restored"] == 3 and out["verified"] == 3
    assert (dest / "a.txt").read_text() == "mesmo conteudo"
    assert verify_vault(vault)["ok"]


def test_create_from_zero():
    out = create_from_zero({"pain": "fila longa", "who": "lojas",
                            "resources": ["programação"],
                            "price_hypothesis": 199})
    assert out["thesis"]
    assert len(out["phases"]) == 4
    assert all(p["kill"] for p in out["phases"])
    assert "não é promessa" in out["honesty"]


def test_read_business_and_recovery(tmp_path):
    data = {"revenue": 10000, "cash": 6000,
            "costs": {"insumos": 4500, "equipe": 4000},
            "channels": {"app": 9000, "rua": 1000},
            "products": {"x": {"revenue": 10000, "cost": 8500}}}
    diag = read_business(data)
    assert diag["margin"] == 1500
    assert diag["leaks"] and diag["attack_order"]
    assert diag["facts"] and diag["hypotheses"]
    ledger = Ledger(tmp_path / "ledger.jsonl")
    plan = recovery_plan(diag, data, target_revenue=16000, weeks=6,
                         ledger=ledger)
    assert plan["gap"] == 6000 and plan["experiments"]
    assert plan["prediction_registered"]
    assert ledger.verify()["ok"]


def test_empire_demo_complete():
    out = empire_demo()
    assert out["from_zero"]["thesis"]
    assert out["business_reading"]["margin"] == -2100
    assert out["recovery"]["gap"] == 13000


def test_intel_feed_requires_source_and_strategies_dispute():
    from alchmist.intel import IntelFeed, generate_strategies
    feed = IntelFeed()
    sem = feed.observe("demanda", "subiu 30%", source="")
    assert sem["seal"] == "HIPOTESE"  # entra rotulado, nunca como fato
    feed.observe("demanda", "busca subiu 30% [F:exemplo]",
                 source="fonte pública", source_content="relatório")
    out = generate_strategies(feed, "primeiros clientes")
    assert out["champion"]
    assert out["briefing"]["facts"]


def test_persuasion_truth_lock():
    from alchmist.persuasion import METHODS, check_copy, negotiation_brief
    assert all(m["truth_lock"] for m in METHODS)
    assert check_copy("resultado garantido, sem risco")["verdict"] == "PROVAR_OU_TIRAR"
    assert check_copy("oferta com prova e garantia escrita")["verdict"] == "OK"
    brief = negotiation_brief("fechar fornecedor")
    assert brief["floor_hidden"] and "revelar teto de gasto" in brief["never"]


def test_validate_experiment_eight_fields():
    from alchmist.empire import validate_experiment
    full = {"action": "oferta real", "owner": "dono", "deadline_days": 7,
            "cost": 0, "cheap_proof": "pagamento ou recusa",
            "metric": "receita", "kill": "sem sinal mata",
            "scale": "com margem dobra"}
    assert validate_experiment(full)["executable"] is True
    weak = validate_experiment({"action": "divulgar mais"})
    assert weak["executable"] is False
    assert "cheap_proof" in weak["missing"] and "kill" in weak["missing"]


def test_validate_paper_report_requires_label_and_benchmark():
    from alchmist.empire import validate_paper_report
    full = {"label": "PAPER", "execution": "simulated", "net_return": 0.7,
            "benchmark": 0.2, "max_drawdown": -1.1, "operations": 2,
            "period": "2026-12", "divergence_vs_benchmark": 0.5}
    assert validate_paper_report(full)["publishable_as_proof"] is True
    naked = dict(full, label="RESULTADO", benchmark=None)
    out = validate_paper_report(naked)
    assert out["publishable_as_proof"] is False
    assert "label_must_be_PAPER" in out["missing"]
    assert "benchmark" in out["missing"]


def test_validate_demand_proof_opinion_is_not_proof():
    from alchmist.empire import validate_demand_proof
    assert validate_demand_proof({"kind": "money", "amount": 50})["is_proof"]
    assert validate_demand_proof(
        {"kind": "real_refusal", "detail": "não pago porque já tenho"})["is_proof"]
    opinion = validate_demand_proof({"kind": "opinion", "detail": "achei legal"})
    assert opinion["is_proof"] is False
