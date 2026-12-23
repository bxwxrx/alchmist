"""Criar do zero, ler um negócio inteiro e recuperar faturamento.

Três capacidades, sem slogan e sem promessa:
1. create_from_zero: observação de dor/mercado/recursos vira teses
   disputadas na Arena, com oferta, receita, custo, canal, prova de
   demanda barata e critério de matar. Número é hipótese rotulada
   até a prova pagar.
2. read_business: receita, custo, margem, caixa, canal, produto,
   cliente, operação e risco viram diagnóstico com fato, hipótese e
   recomendação separados, vazamento nomeado e alavanca maior primeiro.
3. recovery_plan: metas mensuráveis, experimento barato com dono e
   prazo, critério de matar/escalar e previsão registrada para o
   placar cobrar contra o resultado real.
"""
from __future__ import annotations

import math

from .core import Arena, Candidate
from .forge import forge_pipeline, forge_variants
from .truth import evidence_seal

# --- 1. criação do zero -----------------------------------------------------

def _thesis_candidates(obs: dict) -> list[Candidate]:
    pain = obs.get("pain", "dor não nomeada")
    who = obs.get("who", "cliente não nomeado")
    resources = obs.get("resources", [])
    if isinstance(resources, str):
        resources = [resources]
    price = obs.get("price_hypothesis")
    price_txt = (f"Preço hipótese {price} [P]." if price is not None
                 else "Preço ainda sem hipótese [P].")
    base = (f"Dor: {pain}. Cliente: {who}. {price_txt} "
            f"Recursos na mão: {', '.join(resources) or 'nenhum declarado'} [B]. "
            f"Prova barata antes de produzir: pré-venda ou lista de espera "
            f"com sinal real de pagamento [P].")
    seeds = [
        Candidate("oferta-direta", "Oferta direta do zero",
                  base + " Vender a solução pronta, canal direto, "
                         "margem alvo 60% [P], custo de teste baixo [P]."),
        Candidate("servico-primeiro", "Serviço primeiro, produto depois",
                  base + " Começar executando para poucos clientes [P], "
                         "aprender a dor real e só então empacotar [P]."),
        Candidate("lote-fechado", "Lote fechado com caixa antecipado",
                  base + " Lote pequeno fechado, pagamento antecipado [P], "
                         "produzir só o vendido [P]."),
    ]
    variants: list[Candidate] = []
    for seed in seeds:
        variants.extend(forge_variants(seed, ["enxuto", "premium",
                                              "assinatura", "digital"]))
    return seeds + variants


def create_from_zero(observation: dict, ledger=None) -> dict:
    """Da observação ao plano de ataque disputado na Arena."""
    candidates = _thesis_candidates(observation)
    pipe = forge_pipeline(candidates)
    arena = Arena(f"Criar do zero: {observation.get('pain', '')}",
                  ledger=ledger)
    result = arena.run(
        pipe["finalists"],
        attacker=lambda foe, c, ctx: f"{foe.id}: quem paga, quanto e por quê?",
        defender=lambda c, foe, ctx: f"{c.id}: prova barata decide antes da escala",
        recombine=lambda a, b: Candidate(
            "filho-zero", f"{a.title} + {b.title}", a.text + " " + b.text))
    champ = result["champion"]
    return {
        "observation": observation,
        "pipeline": {k: v for k, v in pipe.items() if k != "finalists"},
        "arena": result,
        "thesis": champ["title"] if champ else None,
        "seal": evidence_seal(
            (champ or {}).get("text") or next(
                (c.text for c in pipe["finalists"]
                 if champ and c.id == champ["id"]), ""))["seal"],
        "phases": [
            {"phase": 0, "name": "prova de demanda",
             "action": "oferta mínima + sinal real de pagamento",
             "kill": "sem sinal pago no prazo, tese morre sem custo de produção"},
            {"phase": 1, "name": "primeiro caixa",
             "action": "entregar manual para os primeiros pagantes",
             "kill": "margem real negativa depois do custo completo"},
            {"phase": 2, "name": "repetição",
             "action": "canal que repete sem depender de sorte",
             "kill": "custo de aquisição acima da margem por cliente"},
            {"phase": 3, "name": "escala",
             "action": "automatizar o que já provou, contratar o gargalo",
             "kill": "qualidade ou caixa quebrando com volume"},
        ],
        "honesty": "faturamento não é promessa: número aqui é hipótese "
                   "rotulada até a prova de demanda pagar",
    }


# --- 2. leitura de negócio completo -----------------------------------------

def read_business(data: dict) -> dict:
    """Diagnóstico completo: fato, hipótese e recomendação separados."""
    revenue = float(data.get("revenue", 0))
    if not math.isfinite(revenue):
        raise ValueError("receita não finita não é leitura de negócio")
    if revenue < 0:
        raise ValueError("receita negativa não é leitura de negócio")
    costs = data.get("costs", {})           # nome -> valor mensal
    if any(float(v) < 0 for v in costs.values()):
        raise ValueError("custo negativo não entra: confira os números")
    total_cost = sum(float(v) for v in costs.values())
    margin = revenue - total_cost
    margin_frac = margin / revenue if revenue else 0.0
    cash = float(data.get("cash", 0))
    if not math.isfinite(cash) or not math.isfinite(total_cost):
        raise ValueError("número não finito na leitura do negócio")
    runway = cash / abs(margin) if margin < 0 and cash > 0 else None
    channels = data.get("channels", {})     # canal -> receita
    products = data.get("products", {})     # produto -> {revenue, cost}
    facts, hypotheses, leaks = [], [], []

    facts.append(f"receita {revenue:.2f}, custo total {total_cost:.2f}, "
                 f"margem {margin:.2f} ({margin_frac:.1%})")
    if runway is not None:
        facts.append(f"caixa cobre {runway:.1f} meses no ritmo atual")
    if cash < 0:
        facts.append(f"caixa negativo em {cash:.2f}: já está no vermelho")
    for name, value in sorted(costs.items(), key=lambda kv: -float(kv[1])):
        share = float(value) / revenue if revenue else 0
        if share > 0.30:
            # value = sangramento mensal acima do teto saudável,
            # comparável entre custo e produto
            leaks.append({"where": name, "share_of_revenue": round(share, 4),
                          "value": round(float(value) - 0.30 * revenue, 2),
                          "read": "custo acima de 30% da receita: "
                                  "primeiro suspeito de vazamento"})
    for name, p in products.items():
        pr, pc = float(p.get("revenue", 0)), float(p.get("cost", 0))
        if pr and (pr - pc) / pr < 0.20:
            leaks.append({"where": f"produto:{name}",
                          "share_of_revenue": round(pr / revenue, 4)
                          if revenue else 0,
                          "value": round(0.20 * pr - (pr - pc), 2),
                          "read": "margem de produto abaixo de 20%: "
                                  "preço, custo ou mix errado"})
    if channels and revenue:
        top = max(channels.items(), key=lambda kv: float(kv[1]))
        concentration = float(top[1]) / revenue
        facts.append(f"canal maior {top[0]} concentra {concentration:.0%} "
                     f"da receita")
        if concentration > 1.0:
            hypotheses.append("canal maior que a receita total: "
                              "número inconsistente, conferir a fonte")
        if concentration > 0.70:
            hypotheses.append("dependência de canal único: se ele cair, "
                              "a receita cai junto")
    if margin < 0:
        hypotheses.append("negócio queimando caixa: sem corte ou receita "
                          "nova, o prazo é o runway")
    if data.get("repeat_rate") is None:
        hypotheses.append("recompra não medida: crescimento pode ser "
                          "balde furado sem ninguém ver")

    levers = []
    if leaks:
        biggest = max(leaks, key=lambda l: l["value"])
        levers.append({"lever": f"atacar vazamento em {biggest['where']}",
                       "why": biggest["read"]})
    if margin_frac < 0.30 and revenue:
        levers.append({"lever": "preço/mix: subir margem antes de volume",
                       "why": "volume com margem fina só acelera o vazamento"})
    levers.append({"lever": "prova de demanda do próximo produto/serviço",
                   "why": "receita nova barata de testar vale mais que corte cego"})
    return {"facts": facts, "hypotheses": hypotheses,
            "recommendations": levers, "leaks": leaks,
            "margin": round(margin, 2), "margin_frac": round(margin_frac, 4),
            "runway_months": round(runway, 2) if runway is not None else None,
            "attack_order": [l["lever"] for l in levers]}


# --- experimento sem genérico ----------------------------------------------

EXPERIMENT_FIELDS = (
    "action", "owner", "deadline_days", "cost", "cheap_proof",
    "metric", "kill", "scale",
)


def validate_experiment(experiment: dict) -> dict:
    """Recomendação sem os oito campos é genérica e não entra como plano.

    Ação exata, dono, prazo, custo, prova barata, métrica, critério de
    matar e critério de escalar. Faltar campo não bloqueia explorar a
    ideia rotulada; bloqueia chamá-la de plano executável.
    """
    missing = []
    for field in EXPERIMENT_FIELDS:
        value = experiment.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(field)
    deadline = experiment.get("deadline_days")
    if deadline is not None and (
            isinstance(deadline, bool)
            or not isinstance(deadline, (int, float))
            or not math.isfinite(deadline) or deadline <= 0):
        missing.append("deadline_days_positive")
    cost = experiment.get("cost")
    if cost is not None and (
            isinstance(cost, bool) or not isinstance(cost, (int, float))
            or not math.isfinite(cost) or cost < 0):
        missing.append("cost_non_negative")
    return {"executable": not missing, "missing": sorted(set(missing)),
            "required_fields": list(EXPERIMENT_FIELDS)}


PAPER_REPORT_FIELDS = (
    "label", "execution", "net_return", "benchmark", "max_drawdown",
    "operations", "period", "divergence_vs_benchmark",
)


def validate_paper_report(report: dict) -> dict:
    """Placar de papel sem rótulo é fumaça (dossiê externo v2).

    Relatório simulado só é apresentável com PAPER no cabeçalho,
    execução declarada simulada, retorno líquido de custo, benchmark,
    drawdown, nº de operações, período e divergência contra o
    benchmark. Sem benchmark, divergência não existe e o relatório
    não é publicável como prova.
    """
    missing = [f for f in PAPER_REPORT_FIELDS
               if report.get(f) is None
               or (isinstance(report.get(f), str)
                   and not report[f].strip())]
    if report.get("label") != "PAPER":
        missing.append("label_must_be_PAPER")
    if report.get("execution") != "simulated":
        missing.append("execution_must_be_simulated")
    for field in ("net_return", "benchmark", "max_drawdown",
                  "divergence_vs_benchmark"):
        value = report.get(field)
        if value is not None and (isinstance(value, bool)
                                  or not isinstance(value, (int, float))
                                  or not math.isfinite(value)):
            missing.append(f"{field}_finite_number")
    ops = report.get("operations")
    if ops is not None and (isinstance(ops, bool)
                            or not isinstance(ops, int) or ops < 0):
        missing.append("operations_non_negative_int")
    return {"publishable_as_proof": not missing,
            "missing": sorted(set(missing)),
            "required_fields": list(PAPER_REPORT_FIELDS)}


DEMAND_PROOF_KINDS = ("money", "commitment", "real_refusal")


def validate_demand_proof(proof: dict) -> dict:
    """Prova de demanda é dinheiro, compromisso ou recusa real.

    Pesquisa de opinião, curtida e "achei interessante" não provam
    demanda. Recusa real também é dado: o motivo literal entra no
    registro e três recusas com o mesmo motivo reescrevem a oferta.
    """
    kind = proof.get("kind")
    missing = []
    if kind not in DEMAND_PROOF_KINDS:
        missing.append("kind_money_commitment_or_real_refusal")
    if kind == "money":
        amount = proof.get("amount")
        if (isinstance(amount, bool)
                or not isinstance(amount, (int, float))
                or not math.isfinite(amount) or amount <= 0):
            missing.append("amount_positive")
    if kind in ("commitment", "real_refusal"):
        detail = proof.get("detail")
        if not isinstance(detail, str) or not detail.strip():
            missing.append("detail_literal")
    return {"is_proof": not missing, "missing": sorted(set(missing)),
            "accepted_kinds": list(DEMAND_PROOF_KINDS)}


# --- 3. recuperação de faturamento -------------------------------------------

def recovery_plan(diagnosis: dict, data: dict, target_revenue: float,
                  weeks: int = 8, ledger=None) -> dict:
    """Plano de recuperação mensurável, com previsão para o placar."""
    if weeks <= 0:
        raise ValueError("prazo de recuperação precisa ser positivo")
    if target_revenue < 0:
        raise ValueError("meta de receita negativa não faz sentido")
    revenue = float(data.get("revenue", 0))
    gap = target_revenue - revenue
    experiments = []
    for i, lever in enumerate(diagnosis.get("attack_order", [])[:3], 1):
        experiments.append({
            "id": f"exp-{i}", "lever": lever,
            "action": "teste barato de 7 dias com oferta real e medição diária",
            "owner": "dono do negócio", "deadline_days": 7 * i,
            "cost": 0,
            "cheap_proof": "oferta real com sinal de pagamento ou recusa registrada",
            "kill": "sem sinal mensurável em 7 dias, mata e troca a alavanca",
            "scale": "sinal positivo com margem: dobra o esforço na semana seguinte",
            "metric": "receita_semanal"})
        experiments[-1]["validation"] = validate_experiment(experiments[-1])
    plan = {"current_revenue": revenue, "target_revenue": target_revenue,
            "gap": round(gap, 2), "weeks": weeks,
            "weekly_gap_to_close": round(gap / max(1, weeks), 2),
            "experiments": experiments,
            "honesty": "meta é previsão registrada, não promessa: o placar "
                       "pontua contra o resultado real"}
    if ledger is not None:
        ledger.predict("recuperacao", "receita_mensal", target_revenue,
                       revenue, f"+{weeks}semanas")
        plan["prediction_registered"] = True
    return plan


def empire_demo(ledger=None) -> dict:
    """Demo completa com negócio fictício limpo, do zero à recuperação."""
    zero = create_from_zero({
        "pain": "pequeno restaurante perde pedido por falta de resposta rápida",
        "who": "restaurantes de bairro com delivery próprio",
        "resources": ["programação", "conhecimento de cozinha"],
        "price_hypothesis": 299}, ledger=ledger)
    business = {
        "revenue": 42000, "cash": 18000,
        "costs": {"insumos": 18900, "equipe": 12600, "aluguel": 4200,
                  "taxas_app": 6300, "outros": 2100},
        "channels": {"app": 33600, "balcao": 8400},
        "products": {"prato_principal": {"revenue": 30000, "cost": 16500},
                     "combo_app": {"revenue": 12000, "cost": 10200}},
    }
    diagnosis = read_business(business)
    plan = recovery_plan(diagnosis, business, target_revenue=55000,
                         weeks=8, ledger=ledger)
    return {"from_zero": {"thesis": zero["thesis"], "seal": zero["seal"],
                          "pipeline": zero["pipeline"],
                          "phases": zero["phases"],
                          "honesty": zero["honesty"]},
            "business_reading": diagnosis,
            "recovery": plan}
