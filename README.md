<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo.svg" alt="Alchmist Corporation" width="340">
  </picture>
</p>

# Alchmist

**Sua ideia aguenta ataque?**

O Alchmist é uma arena de decisão, criação e verdade para quem coloca
dinheiro, tempo e reputação na mesa e não aceita decidir no achismo.

Cada candidato entra, é atacado, defende, passa por juízes que
divergem na frente, recebe selo de evidência e entra num placar que
cobra previsão contra resultado real. Não é votação disfarçada de
inteligência. Votação esconde divergência. Aqui, divergência é dado.

Python puro. Núcleo offline. Zero dependência. Sem chave. Sem GPU.
Dado público e sondagem de ativo próprio são opt-in online, fora do
núcleo.

Baixar: https://github.com/bxwxrx/alchmist (Code > Download ZIP)

## O que ele faz

- **Arena de decisão:** ataque e defesa cruzados antes do julgamento;
  painel com mediana, spread, consenso e veto minoritário por ataque
  fatal; campeão e vice recombinam, e o filho só fica se vencer o pai.
- **Verdade com selo:** fonte, briefing, conta e premissa não se
  misturam. Número sem prova pode explorar rotulado como hipótese;
  o que ele não pode é fingir que é fato.
- **Criação do zero:** dor, cliente e recurso viram teses disputadas,
  com oferta, prova de demanda barata, fases e critério de matar.
- **Leitura de negócio inteiro:** receita, custo, margem, caixa,
  canal, produto e risco com fato, hipótese e recomendação separados.
  Vazamento nomeado. Alavanca maior primeiro.
- **Recuperação de faturamento:** meta mensurável, experimento barato
  com responsável e prazo, critério de matar ou escalar e previsão
  registrada para o placar cobrar depois.
- **Estudo contínuo de mercado:** sinal só entra com fonte, data e
  selo. Estratégia nasce do sinal e disputa antes de virar decisão.
- **Persuasão com trava de verdade:** força máxima no caminho lícito.
  Sem promessa falsa, escassez inventada ou prova fabricada.
- **Defesa da própria casa:** guarda de ativo próprio, auditoria de
  segredo e dado pessoal sem imprimir o valor, limpeza de metadado,
  cofre com verificação e compressão com fato protegido.

## Liberdade com trilho mínimo

Padrão é permitir e explorar. Restrição só no passo sem volta:
dinheiro, contato externo, publicação, segredo, dado pessoal,
ilegalidade e destruição irreversível.

Evidência é selo, não trava. Experimento sem prova roda rotulado
`DADO_FALTANTE`; a exploração não para, e o placar cobra depois.

## Prova medida

- **70 de 70 testes verdes.**
- Arena com 16 candidatos e 3 juízes em menos de **10 ms** no
  benchmark incluído.
- Forja de criação: 72 variantes viraram 12 finalistas, economizando
  **83,3%** das chamadas de juiz nesse benchmark.
- Compressão de log repetitivo: 3.208 para 16 tokens, com o fato de
  erro preservado. Em texto denso, o ganho é menor. Dito na lata.
- Pacote auditado sem segredo e sem dado pessoal.

## Rodar

Requer Python 3.10 ou mais novo.

```bash
# Pelo GitHub (Code > Download ZIP):
unzip alchmist-main.zip
cd alchmist-main
# Pelo pacote de download alchmist-0.2.3.zip:
# unzip alchmist-0.2.3.zip && cd alchmist
python3 -m alchmist demo
python3 -m alchmist empire-demo
python3 -m alchmist intel-demo
python3 tests/run_tests.py
```

Instalar como comando, se quiser:

```bash
pip install .
alchmist demo
```

Como biblioteca:

```python
from alchmist import Candidate, run_arena

out = run_arena("Qual frente testar primeiro?", [
    Candidate("a", "Teste pequeno", "30 pedidos [P], custo 200 [B]."),
    Candidate("b", "Serviço local", "5 clientes [P] a 400 [B], receita 2000 [C]."),
])
print(out["champion"]["id"], out["label"])
```

Etiquetas de procedência: `[F:id]` fonte, `[B]` briefing, `[C]` conta
mostrada, `[P]` premissa. Premissa não é proibida. Premissa disfarçada
de fato é.

## Limites honestos

- O juiz heurístico offline é ponto de partida, não oráculo.
- Score de teto exige pelo menos 10 previsões pontuadas contra um
  baseline declarado. Antes disso, a saída é `DADO_FALTANTE`.
- Nenhum número aqui promete faturamento. Hipótese rotulada, prova
  barata, critério de matar.
- A interface pública aceita um motor privado opcional
  (`engine-status`), fora deste pacote. Nenhum mecanismo, parâmetro,
  dado ou placar sensível dele entra aqui, e o Alchmist roda completo
  sem ele.

## Elevar

Juiz, atacante, defensor e recombinador são plugáveis. Traga um juiz
melhor, um ataque mais afiado, uma métrica mais honesta ou uma
integração nova. Plugin declara permissões; nada de telemetria
escondida. Ver `CONTRIBUTING.md` e `docs/PLUGINS.md`.

Documentação completa: `ALCHMIST.md`. Texto de lançamento e versões
curtas: `DIVULGACAO.md`.

## Licença

MIT. Uso livre, inclusive comercial, sem garantia. Texto completo
em `LICENSE`. Publicação autorizada pelo dono em 23/12/2026.


Experimento executável exige oito campos: ação exata, dono, prazo, custo, prova barata, métrica, critério de matar e critério de escalar (`validate_experiment`). Sem isso, é ideia rotulada para explorar, não plano.
