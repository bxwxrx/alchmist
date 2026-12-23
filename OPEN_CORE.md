# Fronteira público × privado

O Alchmist é open source (MIT). A ferramenta de decisão é pública.
O motor privado opcional do dono não é.

## Três camadas

1. **Pública** — este repositório: Arena, verdade com selo, forja,
   criação do zero, leitura de negócio, recuperação de faturamento,
   estudo de mercado, persuasão com trava de verdade, defesa da
   própria casa, liberdade com trilho mínimo e placar.
2. **Interface** — `alchmist/engine.py`: hipótese rotulada entra,
   resumo redigido por allowlist sai. Nenhum mecanismo, parâmetro,
   dado ou placar sensível do motor privado atravessa essa fronteira.
3. **Privada** — fora deste repositório: estratégia, calibração,
   dado próprio e placar sensível do dono. Não é publicada, não é
   vendida e não migra para a camada pública sem palavra expressa
   do dono. Não existe prazo automático de migração.

## Regras

- O pacote público nasce de allowlist, com auditoria de segredo e
  dado pessoal e varredura de marcadores privados. Marcador privado
  no pacote recusa o empacotamento, sem flag para pular.
- Relatório simulado só é apresentável com rótulo `PAPER`, execução
  declarada simulada, benchmark e divergência contra o benchmark
  (`validate_paper_report`). Papel nunca se apresenta como resultado
  real.
- Prova de demanda é dinheiro, compromisso ou recusa real
  (`validate_demand_proof`). Opinião não é prova.
- Quem usa a ferramenta decide. O Alchmist não vende sinal, não
  promete retorno e não opera dinheiro de ninguém.
