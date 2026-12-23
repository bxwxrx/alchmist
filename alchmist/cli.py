"""CLI do Alchmist. Offline, sem chave, sem burocracia.

  python3 -m alchmist demo
  python3 -m alchmist run examples/decisao.json
  python3 -m alchmist spec examples/spec.md
  python3 -m alchmist pack arquivo.log
  python3 -m alchmist predict --arena demo --metric vendas --value 120 --baseline 80 --due 2027-01-01
  python3 -m alchmist resolve --arena demo --metric vendas --actual 131
  python3 -m alchmist scoreboard
  python3 -m alchmist check "rm -rf /"
  python3 -m alchmist mode spend_money
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import Arena, Candidate
from .evidence import spec_gate
from .freedom import decide
from .ledger import Ledger
from .pack import pack_context
from .safety import check_command
from .guard import check_target, probe_own_asset, TargetRefused
from .audit import audit_package, clean_metadata, inspect_metadata
from .empire import empire_demo
from .truth import truth_report
from .vault import snapshot, restore, verify_vault
from .intel import IntelFeed, generate_strategies
from .persuasion import METHODS, check_copy
from .engine import engine_status

DEMO = [
    Candidate("a", "Pré-venda enxuta",
              "Testar demanda com 30 pedidos [P] antes de produzir. "
              "Custo de teste 200 [B]. Margem alvo 60% [P]."),
    Candidate("b", "Serviço local rápido",
              "Fechar 5 clientes [P] a 400 [B] no mês. Entrega em 7 dias [C]. "
              "Receita 2000 [C] com custo 300 [B]."),
    Candidate("c", "Esperar o caixa maior",
              "Sem gasto agora. Receita 0 [C] no mês. Risco de perder a "
              "janela em 90 dias [P]."),
]


def _ledger(args) -> Ledger:
    return Ledger(args.ledger)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="alchmist",
        description="Alchmist: arena de decisão, criação e verdade. "
                    "Liberdade máxima; trava só no passo sem volta.")
    p.add_argument("--ledger", default=".alchmist/ledger.jsonl",
                   help="arquivo do registro e do placar")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="rodar a arena de demonstração")
    r = sub.add_parser("run", help="disputar candidatos de um JSON"); r.add_argument("file")
    r.add_argument("--mode", default="explore",
                   choices=["explore", "build", "execute"])
    s = sub.add_parser("spec", help="revisar especificação antes de codar"); s.add_argument("file")
    pk = sub.add_parser("pack", help="comprimir contexto protegendo fato"); pk.add_argument("file")
    pr = sub.add_parser("predict", help="registrar previsão com baseline")
    pr.add_argument("--arena", required=True); pr.add_argument("--metric", required=True)
    pr.add_argument("--value", type=float, required=True)
    pr.add_argument("--baseline", type=float, required=True)
    pr.add_argument("--due", required=True)
    rs = sub.add_parser("resolve", help="fechar previsão com resultado real")
    rs.add_argument("--arena", required=True); rs.add_argument("--metric", required=True)
    rs.add_argument("--actual", type=float, required=True)
    sub.add_parser("scoreboard", help="mostrar o placar contra baseline")
    ck = sub.add_parser("check", help="checar comando antes de executar"); ck.add_argument("command")
    md = sub.add_parser("mode", help="decidir liberdade ou trava de uma ação"); md.add_argument("action")
    md.add_argument("--mode", default="explore")
    gd = sub.add_parser("guard", help="só mira ativo autorizado"); gd.add_argument("target")
    gd.add_argument("--allow", action="append", required=True)
    gd.add_argument("--probe", action="store_true")
    au = sub.add_parser("audit", help="auditar segredo e dado pessoal sem expor"); au.add_argument("path")
    cm = sub.add_parser("clean-meta", help="limpar metadado de foto"); cm.add_argument("file")
    cm.add_argument("--write", action="store_true")
    tr = sub.add_parser("truth", help="selar evidência e achar contradição"); tr.add_argument("file")
    sub.add_parser("empire-demo", help="criar do zero, ler negócio e recuperar")
    sub.add_parser("intel-demo", help="estudar mercado com fonte e selo")
    sub.add_parser("methods", help="listar persuasão lícita com trava")
    sub.add_parser("engine-status", help="resumo redigido do motor privado opcional")
    cc = sub.add_parser("check-copy", help="apontar promessa sem prova"); cc.add_argument("text")
    sn = sub.add_parser("snapshot", help="guardar snapshot com dedupe"); sn.add_argument("source")
    sn.add_argument("vault")
    rs2 = sub.add_parser("restore", help="restaurar snapshot do cofre"); rs2.add_argument("vault")
    rs2.add_argument("snap_id"); rs2.add_argument("dest")
    args = p.parse_args(argv)

    if args.cmd == "demo":
        out = Arena("Qual frente gera caixa primeiro?",
                    ledger=_ledger(args)).run(
            DEMO,
            attacker=lambda foe, c, ctx: f"{foe.id} ataca {c.id}: premissa frágil",
            defender=lambda c, foe, ctx: f"{c.id} defende: teste pequeno e reversível",
            recombine=lambda a, b: Candidate(
                "filho", f"{a.title} + {b.title}",
                a.text + " " + b.text + " Combinado com teste reversível."))
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif args.cmd == "run":
        data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        cands = [Candidate(c["id"], c["title"], c["text"],
                           c.get("decision", "")) for c in data["candidates"]]
        out = Arena(data["task"], ledger=_ledger(args),
                    mode=args.mode).run(cands)
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif args.cmd == "spec":
        print(json.dumps(spec_gate(Path(args.file).read_text(encoding="utf-8")),
                         ensure_ascii=False, indent=2))
    elif args.cmd == "pack":
        out = pack_context(Path(args.file).read_text(encoding="utf-8",
                                                    errors="replace"))
        print(json.dumps({k: v for k, v in out.items() if k != "text"},
                         ensure_ascii=False, indent=2))
    elif args.cmd == "predict":
        print(json.dumps(_ledger(args).predict(
            args.arena, args.metric, args.value, args.baseline, args.due),
            ensure_ascii=False))
    elif args.cmd == "resolve":
        led = _ledger(args)
        led.resolve(args.arena, args.metric, args.actual)
        print(json.dumps(led.scoreboard(), ensure_ascii=False, indent=2))
    elif args.cmd == "scoreboard":
        led = _ledger(args)
        print(json.dumps({**led.scoreboard(), "chain": led.verify()},
                         ensure_ascii=False, indent=2))
    elif args.cmd == "check":
        out = check_command(args.command)
        print(json.dumps(out, ensure_ascii=False))
        return 0 if out["allowed"] else 2
    elif args.cmd == "guard":
        try:
            out = (probe_own_asset(args.target, args.allow) if args.probe
                   else {"host": check_target(args.target, args.allow),
                         "allowed": True})
        except TargetRefused as exc:
            print(json.dumps({"allowed": False, "reason": str(exc)},
                             ensure_ascii=False))
            return 2
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif args.cmd == "audit":
        out = audit_package(args.path)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out["clean"] else 2
    elif args.cmd == "clean-meta":
        data = Path(args.file).read_bytes()
        before = inspect_metadata(data)
        cleaned = clean_metadata(data)
        if args.write:
            Path(args.file).write_bytes(cleaned)
        print(json.dumps({"before": before,
                          "after": inspect_metadata(cleaned),
                          "bytes_before": len(data),
                          "bytes_after": len(cleaned),
                          "written": args.write}, ensure_ascii=False))
    elif args.cmd == "truth":
        print(json.dumps(truth_report(
            Path(args.file).read_text(encoding="utf-8")),
            ensure_ascii=False, indent=2))
    elif args.cmd == "empire-demo":
        print(json.dumps(empire_demo(ledger=_ledger(args)),
                         ensure_ascii=False, indent=2))
    elif args.cmd == "intel-demo":
        feed = IntelFeed()
        feed.observe("demanda", "busca pelo serviço subiu 30% [F:exemplo]",
                     source="fonte pública de exemplo",
                     source_content="relatório público de exemplo")
        feed.observe("preco", "concorrente cobra 199 [F:catalogo-publico]",
                     source="catálogo público")
        out = generate_strategies(feed, "primeiros 20 clientes pagantes",
                                  ledger=_ledger(args))
        print(json.dumps({"champion": out["champion"],
                          "briefing": out["briefing"],
                          "pipeline": out["pipeline"],
                          "honesty": out["honesty"]},
                         ensure_ascii=False, indent=2))
    elif args.cmd == "engine-status":
        print(json.dumps(engine_status(), ensure_ascii=False, indent=2))
    elif args.cmd == "methods":
        print(json.dumps(METHODS, ensure_ascii=False, indent=2))
    elif args.cmd == "check-copy":
        out = check_copy(args.text)
        print(json.dumps(out, ensure_ascii=False))
        return 0 if out["verdict"] == "OK" else 2
    elif args.cmd == "snapshot":
        print(json.dumps(snapshot(args.source, args.vault),
                         ensure_ascii=False))
    elif args.cmd == "restore":
        print(json.dumps(restore(args.vault, args.snap_id, args.dest),
                         ensure_ascii=False))
    elif args.cmd == "mode":
        d = decide(args.action, args.mode)
        print(json.dumps(d.__dict__, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
