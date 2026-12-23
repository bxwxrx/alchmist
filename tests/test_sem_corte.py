"""Regressão anti-corte: padrão permitir, selo não trava, teto sobe."""
from alchmist.core import Arena, Candidate, Verdict
from alchmist.forge import forge_pipeline, forge_variants
from alchmist.freedom import PluginManifest, decide
from alchmist.intel import IntelFeed


def test_acao_nova_explora_mas_typo_de_dura_nao():
    assert decide("testar_hipotese_nova", "explore").allowed
    assert decide("testar_hipotese_nova", "build").allowed
    assert decide("testar_hipotese_nova", "execute").needs_approval
    assert not decide("spend_monei", "explore").allowed
    assert not decide("read_secret", "explore").allowed
    assert decide("spend_money", "execute").needs_approval


def test_plugin_livre_e_aprovado_entram_never_nao():
    assert PluginManifest("p", "1", ["read_local", "network"]).check(set())["allowed"]
    assert PluginManifest("p", "1", ["publish"]).check({"publish"})["allowed"]
    assert not PluginManifest("p", "1", ["publish"]).check(set())["allowed"]
    assert not PluginManifest("p", "1", ["read_secret"]).check({"read_secret"})["allowed"]


def test_angulo_e_sinal_novos_entram_rotulados():
    v = forge_variants(Candidate("s", "S", "texto"), ["angulo-do-dono"])
    assert v and "angulo-do-dono" in v[0].id
    f = IntelFeed()
    assert f.observe("sinal-novo", "demanda subindo [P]", "fonte x")["kind"] == "sinal-novo"
    sem = f.observe("demanda", "acho que vende 100 [P]", "")
    assert sem["seal"] == "HIPOTESE"
    assert sem["text"] in f.briefing()["hypotheses"]


def test_forge_sem_teto_artificial_de_finalistas():
    cands = [Candidate(f"c{i}", f"C{i}",
                       f"ideia {i} teste barato canal cliente oferta preco demanda " * 3)
             for i in range(30)]
    pipe = forge_pipeline(cands)
    assert len(pipe["finalists"]) == pipe["after_pareto"] == 30
    assert len(forge_pipeline(cands, judge_budget=5)["finalists"]) == 5


def test_veto_generico_nao_capa_campeao_mas_lei_veta():
    def judge(fatal):
        return lambda c, ctx: Verdict(
            "j", {"impacto": 9, "viabilidade": 9, "robustez": 9,
                  "custo": 9, "velocidade": 9}, fatal=fatal)
    r = Arena("t", judges=[judge("risco a testar")]).run(
        [Candidate("a", "A", "ideia forte"), Candidate("b", "B", "outra")],
        recombine=lambda a, b: Candidate("kid", "Kid", a.text + b.text))
    assert r["label"] == "RISCO_FATAL"
    assert r["champion"]["score"] == 90.0
    assert "testar pequeno" in r["recommendation"]
    assert any(x["id"] == "kid" for x in r["ranking"])
    r2 = Arena("t", judges=[judge("quebra a lei")]).run(
        [Candidate("a", "A", "ideia")])
    assert r2["label"] == "VETADO"


def test_evidencia_e_selo_nao_punicao_de_score():
    sem_numero = Arena("t").run([Candidate("a", "A", "x " * 200)])
    com_premissa = Arena("t").run([Candidate(
        "b", "B", "vender 100 unidades por 50 reais em 30 dias " * 8)])
    assert com_premissa["label"] == "DADO_FALTANTE"
    assert com_premissa["champion"]["score"] >= sem_numero["champion"]["score"] - 15


def test_id_duplicado_e_juiz_parcial_nao_barram():
    r = Arena("t", judges=[]).run(
        [Candidate("a", "A", "ideia um"), Candidate("a", "A2", "ideia dois")])
    assert len(r["ranking"]) == 2
    v = Verdict("j", {"impacto": 10, "criterio-novo": 10})
    assert v.total == 100.0


def test_json_depois_do_subcomando():
    import subprocess, sys
    r = subprocess.run([sys.executable, "-m", "alchmist", "demo", "--json"],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip().startswith("{")


def test_exemplos_nao_vencidos():
    import json, pathlib
    raiz = pathlib.Path(__file__).resolve().parent.parent
    emp = json.loads((raiz / "examples/empire-demo-output.json").read_text())
    assert emp["from_zero"]["seal"] == "DADO_FALTANTE"
    bench = json.loads((raiz / "examples/benchmark-output.json").read_text())
    assert bench["arena_16_candidates_3_judges_ms"] < 20
