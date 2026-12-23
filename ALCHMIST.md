<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo.svg" alt="Alchmist Corporation" width="340">
  </picture>
</p>

# Alchmist

**Sua ideia aguenta ataque?**

Decisão com ataque, defesa e verdade. Criação do zero, leitura de
negócio inteiro e recuperação de faturamento — sem número inventado.

O Alchmist é leve, offline e feito para quem precisa decidir onde
colocar dinheiro, tempo e reputação sem decidir no achismo. Cada ideia
entra na arena: é atacada, defende, passa por juízes que divergem na
frente, recebe selo de evidência e entra num placar que cobra previsão
contra resultado real.

Não são vários modelos votando. Votação esconde divergência. Aqui,
divergência é dado.

## Para quem

- Fundador ou operador escolhendo qual frente atacar primeiro.
- Dev que quer motor de decisão extensível, sem dependência pesada.
- Negócio que precisa de leitura completa e plano de recuperação.
- Quem estuda mercado e quer estratégia com fonte, data e selo, não
  opinião disfarçada de fato.

## O que faz

### 1. Arena de decisão

Candidatos disputam com ataque e defesa cruzados antes do julgamento.
O painel mostra mediana, spread, consenso e veto minoritário por
ataque fatal. Campeão e vice recombinam; o filho só fica se vencer o
pai. Rating acompanha quem vence de verdade, não quem fala bonito.

### 2. Verdade com selo

Toda afirmação carrega procedência: `[F:id]` fonte, `[B]` briefing,
`[C]` conta mostrada, `[P]` premissa. O selo vai de OURO a
`DADO_FALTANTE`. Número sem fonte pode explorar rotulado como
hipótese. O que ele não pode é fingir que é fato. Fonte travada por
hash denuncia mudança. Contradição numérica aparece.

### 3. Criar do zero

Dor, cliente e recurso viram teses disputadas na arena, com oferta,
prova de demanda barata, fases — prova, primeiro caixa, repetição,
escala — e critério de matar em cada fase.

Fato: faturamento não é promessa. Hipótese: todo número de receita
antes da prova. Recomendação: provar demanda com sinal real de
pagamento antes de produzir em escala.

### 4. Ler um negócio inteiro

Receita, custo, margem, caixa, canal, produto e risco viram leitura
com fato, hipótese e recomendação separados. Vazamento de margem é
nomeado. A alavanca de maior retorno vem primeiro. Sem diagnóstico
genérico, sem plano de gaveta.

### 5. Recuperar faturamento

Meta mensurável, experimento barato com responsável e prazo, critério
de matar ou escalar e previsão registrada para o placar cobrar contra
o resultado real. Se não recuperou, o placar mostra. Se recuperou,
mostra também — com baseline declarado, não com maquiagem.

### 6. Estudar mercado sem parar

Sinal só entra com fonte, data e selo. Estratégia nasce do sinal e
disputa na arena antes de virar decisão. Persuasão no teto lícito:
ancoragem verdadeira, prova social real, escassez real, reciprocidade,
autoridade provada, silêncio na negociação e garantia honesta. Cada
método com trava de verdade. Copy com promessa sem prova é apontada
para provar ou tirar.

### 7. Liberdade com trilho mínimo

Padrão é permitir e explorar. Restrição só no passo sem volta:
dinheiro, contato externo, publicação, segredo, dado pessoal,
ilegalidade e destruição irreversível. Evidência é selo, não trava.
Ver `docs/FREEDOM.md`.

### 8. Defesa da própria casa

Guarda de ativo próprio: reconhecimento só mira ativo autorizado;
alvo de terceiro é recusado antes de rodar. Auditoria de segredo e
dado pessoal com redação, sem imprimir o valor. Limpeza de metadado
de foto. Cofre com dedupe e verificação. Compressão de contexto com
fato protegido.

A interface pública aceita um motor privado opcional
(`engine-status`), fora deste pacote. Nenhum mecanismo, parâmetro,
dado ou placar sensível dele entra aqui, e o Alchmist roda completo
sem ele.

## Instalação

Requer Python 3.10 ou mais novo. Zero dependência, sem chave, sem GPU,
funciona offline.

```bash
# Pelo GitHub (Code > Download ZIP):
unzip alchmist-main.zip
cd alchmist-main
# Pelo pacote de download alchmist-0.2.3.zip:
# unzip alchmist-0.2.3.zip && cd alchmist
python3 -m alchmist demo
python3 tests/run_tests.py
```

Instalar como comando, se quiser:

```bash
pip install .
alchmist demo
```

## Uso, com saída conferida

Arena de decisão:

```bash
python3 -m alchmist demo
```

Saída conferida nesta versão: campeão “Serviço local rápido”, score
53.53, evidência OK, spread 4.8 e consenso forte.

Criar do zero, ler negócio e recuperar faturamento:

```bash
python3 -m alchmist empire-demo
```

Saída conferida nesta versão: tese vencedora com selo DADO_FALTANTE (premissa rotulada, prova barata decide); forja
com 15 variantes e economia de 46,67% das chamadas de juiz nesse
demo; leitura de negócio fictício com margem de -5,0% e caixa para
8,6 meses; plano de recuperação com experimentos e critério de matar.

Estudo de mercado e persuasão:

```bash
python3 -m alchmist intel-demo
python3 -m alchmist methods
python3 -m alchmist check-copy "resultado garantido sem prova"
```

Placar de previsões:

```bash
python3 -m alchmist predict --arena demo --metric vendas --value 120 --baseline 80 --due 2027-01-01
python3 -m alchmist resolve --arena demo --metric vendas --actual 131
python3 -m alchmist scoreboard
```

Defesa e verdade:

```bash
python3 -m alchmist guard loja.exemplo.com.br --allow '*.exemplo.com.br'
python3 -m alchmist audit .
python3 -m alchmist clean-meta assets/logo.png  # troque pela sua foto
python3 -m alchmist truth examples/spec.md  # troque pelo seu documento
python3 -m alchmist check "rm -rf /"
python3 -m alchmist mode spend_money
```

Como biblioteca:

```python
from alchmist import Candidate, run_arena

out = run_arena("Qual frente testar primeiro?", [
    Candidate("a", "Teste pequeno", "30 pedidos [P], custo 200 [B]."),
    Candidate("b", "Serviço local", "5 clientes [P] a 400 [B], receita 2000 [C]."),
])
print(out["champion"], out["label"])
```

## Arquitetura

| Módulo | Função |
|---|---|
| `core.py` | ataque, defesa, painel, divergência, rating, recombinação |
| `evidence.py` | portão de evidência e revisão de especificação |
| `freedom.py` | modos de liberdade e manifesto de plugin |
| `ledger.py` | registro append-only com hash e placar de previsões |
| `memory.py` | memória local com recall BM25 |
| `pack.py` | compressão de contexto com fato protegido e cache |
| `safety.py` | camada pré-execução opcional |
| `guard.py` | guarda de ativo próprio e sondagem defensiva |
| `truth.py` | selo de evidência, fonte pinada por hash, contradição |
| `audit.py` | segredo e dado pessoal redigidos; metadado JPEG/PNG |
| `forge.py` | geração em massa, dedupe, poda e orçamento de juiz |
| `vault.py` | snapshot por conteúdo com dedupe e verificação |
| `empire.py` | criar do zero, ler negócio inteiro, recuperar faturamento |
| `intel.py` | estudo contínuo de mercado e estratégias disputadas |
| `persuasion.py` | persuasão lícita com trava de verdade |
| `publicdata.py` | dado público brasileiro com cache e allowlist |
| `engine.py` | interface de motor privado opcional, resumo redigido |
| `cli.py` | linha de comando |

Juiz, atacante, defensor e recombinador são plugáveis: regra
determinística, modelo local ou API de quem usa. Ver `docs/PLUGINS.md`.

## Prova medida

- **70 de 70 testes verdes** com `python3 tests/run_tests.py`.
- Arena com 16 candidatos e 3 juízes em menos de **10 ms** no
  benchmark incluído.
- Forja de criação: 72 variantes viraram 12 finalistas, economizando
  **83,3%** das chamadas de juiz nesse benchmark.
- Compressão de log repetitivo de 3.208 para 16 tokens, com fato de
  erro preservado. Em texto denso, o ganho é menor.
- Pacote auditado sem segredo e sem dado pessoal.

## Limites honestos

- O juiz heurístico offline é ponto de partida, não oráculo.
  Qualidade real vem de juízes melhores e do placar contra resultado.
- Score de teto exige pelo menos 10 previsões pontuadas contra um
  baseline declarado. Antes disso, a saída é `DADO_FALTANTE`.
- Nenhum número aqui promete faturamento. Hipótese rotulada, prova
  barata, critério de matar. Quem promete o resto está vendendo sonho.
- Persuasão é lícita e com trava de verdade. Engano, promessa falsa,
  identidade falsa, coleta sem consentimento e spam ficam fora porque
  queimam nome e conta, não porque a ferramenta tem medo.

## Roadmap

1. Primeiro placar real com 10 previsões pontuadas contra baseline.
2. Juiz de outra família de modelo, plugável pelo manifesto.
3. Visualização da arena e do placar.
4. Pacotes de método por setor: varejo, serviço local, delivery.
5. Integrações com harness de agente via plugin.

## Elevar o Alchmist

Ele foi feito para ser elevado: juiz novo, atacante novo, métrica
nova, integração nova. Plugin declara permissões no manifesto; nada
de telemetria escondida. Ver `CONTRIBUTING.md` e `docs/PLUGINS.md`.

## Licença

MIT. Uso livre, inclusive comercial, sem garantia. Texto completo
em `LICENSE`. Publicação autorizada pelo dono em 23/12/2026.


Experimento executável exige oito campos: ação exata, dono, prazo, custo, prova barata, métrica, critério de matar e critério de escalar (`validate_experiment`). Sem isso, é ideia rotulada para explorar, não plano.
