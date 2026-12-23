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

from .audit import audit_package, clean_metadata, inspect_metadata
from .core import Arena, Candidate
from .empire import empire_demo
from .engine import engine_status
from .evidence import spec_gate
from .freedom import decide
from .guard import TargetRefused, check_target, probe_own_asset
from .intel import IntelFeed, generate_strategies
from .ledger import Ledger
from .pack import pack_context
from .persuasion import METHODS, check_copy
from .safety import check_command
from .truth import truth_report
from .vault import restore, snapshot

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


def _emit(args, out: dict, summary: str = "") -> None:
    """Resumo humano primeiro; JSON completo logo abaixo.

    Com --json, só JSON puro, para script e pipe.
    """
    if summary and not getattr(args, "json", False):
        print(summary)
        print("--- detalhe completo em JSON ---")
    print(json.dumps(out, ensure_ascii=False, indent=2))


def _arena_summary(out: dict) -> str:
    champ = out.get("champion") or {}
    div = champ.get("divergence", {})
    linhas = [
        f"Campeão: {champ.get('title', 'sem candidato')} "
        f"(score {champ.get('score', '-')}, evidência "
        f"{champ.get('evidence', '-')}, consenso {div.get('consensus', '-')}, "
        f"spread {div.get('spread', '-')})",
        f"Selo da arena: {out.get('label', '-')} — "
        f"{out.get('recommendation', '')}",
    ]
    if out.get("child"):
        linhas.append(
            "Filho campeão×vice: "
            + ("venceu o pai" if out["child"].get("beats_champion")
               else "não venceu o pai"))
    return "\n".join(linhas)


def _ledger(args) -> Ledger:
    return Ledger(args.ledger or ".alchmist/ledger.jsonl")


def _demo_ledger(args):
    """Demo não polui o placar real: só grava se o dono apontar o ledger."""
    return Ledger(args.ledger) if args.ledger else None


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="alchmist",
        description="Alchmist: arena de decisão, criação e verdade. "
                    "Liberdade máxima; trava só no passo sem volta.",
        epilog="Exemplos: alchmist demo | alchmist run examples/decisao.json "
               "| alchmist spec examples/spec.md | alchmist scoreboard. "
               "Código de saída 2 = veredito negativo ou erro de uso.")
    p.add_argument("--ledger", default=None,
                   help="arquivo do registro e do placar")
    from . import __version__
    p.add_argument("--version", action="version",
                   version=f"alchmist {__version__}")
    p.add_argument("--json", action="store_true",
                   help="só JSON puro, sem resumo humano (para script)")
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--ledger", default=argparse.SUPPRESS,
                       help="arquivo do registro e do placar")
    comum.add_argument("--json", action="store_true",
                       default=argparse.SUPPRESS,
                       help="só JSON puro, sem resumo humano (para script)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", parents=[comum], help="rodar a arena de demonstração")
    r = sub.add_parser("run", parents=[comum], help="disputar candidatos de um JSON")
    r.add_argument("file", help='JSON {"task": "...", "candidates": '
                                '[{"id","title","text"}]} — ver '
                                'examples/decisao.json')
    r.add_argument("--mode", default="explore",
                   choices=["explore", "build", "execute"])
    s = sub.add_parser("spec", parents=[comum], help="revisar especificação antes de codar"); s.add_argument("file")
    pk = sub.add_parser("pack", parents=[comum], help="comprimir contexto protegendo fato"); pk.add_argument("file")
    pr = sub.add_parser("predict", parents=[comum], help="registrar previsão com baseline")
    pr.add_argument("--arena", required=True); pr.add_argument("--metric", required=True)
    pr.add_argument("--value", type=float, required=True)
    pr.add_argument("--baseline", type=float, required=True)
    pr.add_argument("--due", required=True)
    rs = sub.add_parser("resolve", parents=[comum], help="fechar previsão com resultado real")
    rs.add_argument("--arena", required=True); rs.add_argument("--metric", required=True)
    rs.add_argument("--actual", type=float, required=True)
    sub.add_parser("scoreboard", parents=[comum], help="mostrar o placar contra baseline")
    ck = sub.add_parser("check", parents=[comum], help="checar comando antes de executar"); ck.add_argument("command")
    md = sub.add_parser("mode", parents=[comum], help="decidir liberdade ou trava de uma ação"); md.add_argument("action")
    md.add_argument("--mode", default="explore",
                    choices=["explore", "build", "execute"])
    gd = sub.add_parser("guard", parents=[comum], help="só mira ativo autorizado"); gd.add_argument("target")
    gd.add_argument("--allow", action="append", required=True)
    gd.add_argument("--probe", action="store_true")
    au = sub.add_parser("audit", parents=[comum], help="auditar segredo e dado pessoal sem expor"); au.add_argument("path")
    cm = sub.add_parser("clean-meta", parents=[comum], help="limpar metadado de foto"); cm.add_argument("file")
    cm.add_argument("--write", action="store_true")
    tr = sub.add_parser("truth", parents=[comum], help="selar evidência e achar contradição"); tr.add_argument("file", help="arquivo de texto com evidências etiquetadas")
    sub.add_parser("empire-demo", parents=[comum], help="criar do zero, ler negócio e recuperar")
    sub.add_parser("intel-demo", parents=[comum], help="estudar mercado com fonte e selo")
    sub.add_parser("methods", parents=[comum], help="listar persuasão lícita com trava")
    sub.add_parser("engine-status", parents=[comum], help="resumo redigido do motor privado opcional")
    cc = sub.add_parser("check-copy", parents=[comum], help="apontar promessa sem prova"); cc.add_argument("text")
    sn = sub.add_parser("snapshot", parents=[comum], help="guardar snapshot com dedupe"); sn.add_argument("source")
    sn.add_argument("vault")
    rs2 = sub.add_parser("restore", parents=[comum], help="restaurar snapshot do cofre"); rs2.add_argument("vault")
    rs2.add_argument("snap_id"); rs2.add_argument("dest")
    args = p.parse_args(argv)

    if args.cmd == "demo":
        out = Arena("Qual frente gera caixa primeiro?",
                    ledger=_demo_ledger(args)).run(
            DEMO,
            attacker=lambda foe, c, ctx: f"{foe.id} ataca {c.id}: premissa frágil",
            defender=lambda c, foe, ctx: f"{c.id} defende: teste pequeno e reversível",
            recombine=lambda a, b: Candidate(
                "filho", f"{a.title} + {b.title}",
                a.text + " " + b.text + " Combinado com teste reversível."))
        _emit(args, out, _arena_summary(out))
    elif args.cmd == "run":
        data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        cands = [Candidate(c["id"], c["title"], c["text"],
                           c.get("decision", "")) for c in data["candidates"]]
        out = Arena(data["task"], ledger=_ledger(args),
                    mode=args.mode).run(cands)
        _emit(args, out, _arena_summary(out))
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
        antes = led.scoreboard()["scored"]
        led.resolve(args.arena, args.metric, args.actual)
        board = led.scoreboard()
        if board["scored"] == antes:
            print("aviso: nenhuma previsão aberta com essa arena/métrica; "
                  "nada foi pontuado", file=sys.stderr)
        _emit(args, board,
              f"Placar: {board['scored']} pontuada(s), veredito "
              f"{board['verdict']}")
    elif args.cmd == "scoreboard":
        led = _ledger(args)
        board = {**led.scoreboard(), "chain": led.verify()}
        _emit(args, board,
              f"Placar: {board['scored']} previsão(ões) pontuada(s), "
              f"{board['wins_vs_baseline']} acima do baseline — "
              f"veredito {board['verdict']}")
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
        result = {"before": before,
                  "after": inspect_metadata(cleaned),
                  "bytes_before": len(data),
                  "bytes_after": len(cleaned),
                  "written": args.write}
        if before["format"] == "unknown":
            result["warning"] = ("formato não reconhecido (só JPEG/PNG): "
                                 "nada foi limpo")
        print(json.dumps(result, ensure_ascii=False))
    elif args.cmd == "truth":
        print(json.dumps(truth_report(
            Path(args.file).read_text(encoding="utf-8")),
            ensure_ascii=False, indent=2))
    elif args.cmd == "empire-demo":
        out = empire_demo(ledger=_demo_ledger(args))
        diag = out["business_reading"]
        _emit(args, out,
              f"Tese do zero: {out['from_zero']['thesis']} "
              f"(selo {out['from_zero']['seal']})\n"
              f"Negócio lido: margem {diag['margin']:.2f} "
              f"({diag['margin_frac']:.1%}), "
              f"{len(diag['leaks'])} vazamento(s) nomeado(s)\n"
              f"Recuperação: meta {out['recovery']['target_revenue']:.2f} "
              f"em {out['recovery']['weeks']} semanas — meta é previsão "
              f"registrada, não promessa")
    elif args.cmd == "intel-demo":
        feed = IntelFeed()
        feed.observe("demanda", "busca pelo serviço subiu 30% [F:exemplo]",
                     source="fonte pública de exemplo",
                     source_content="relatório público de exemplo")
        feed.observe("preco", "concorrente cobra 199 [F:catalogo-publico]",
                     source="catálogo público")
        out = generate_strategies(feed, "primeiros 20 clientes pagantes",
                                  ledger=_demo_ledger(args))
        _emit(args, {"champion": out["champion"],
                     "briefing": out["briefing"],
                     "pipeline": out["pipeline"],
                     "honesty": out["honesty"]},
              f"Estratégia campeã: {out['champion']}\n"
              f"Sinais estudados: {out['briefing']['signals']} "
              f"({len(out['briefing']['facts'])} fato(s), "
              f"{len(out['briefing']['hypotheses'])} hipótese(s))\n"
              f"{out['honesty']}")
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


def _main_safe() -> int:
    try:
        return main()
    except FileNotFoundError as exc:
        alvo = exc.filename or str(exc).removeprefix(
            "nada para auditar em: ").removeprefix(
            "origem do snapshot não é pasta: ")
        print(f"erro: arquivo ou pasta não encontrado: {alvo}",
              file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"erro: JSON inválido ({exc.msg}, linha {exc.lineno})",
              file=sys.stderr)
        return 2
    except (ValueError, KeyError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(_main_safe())
