# Liberdade com trilho mínimo

Restrição artificial perde oportunidade. Padrão é permitir e explorar.
Restrição só onde há dano irreversível: dinheiro, contato externo,
publicação, segredo, dado pessoal ou ilegalidade.

## Modos
- **explore**: sandbox livre. Local e reversível roda sem perguntar.
- **build**: construção com registro no ledger.
- **execute**: aprovação só no passo irreversível; o resto flui.

## Evidência é selo, não trava
Experimento sem prova roda rotulado `DADO_FALTANTE`. O selo classifica
a confiança e o placar cobra depois; a exploração não para e o score
não é punido por falta de prova. Ação nova, ângulo novo, tipo de
sinal novo e critério novo de juiz entram rotulados: lista conhecida
é ponto de partida, não teto. Ataque fatal genérico de um juiz rotula
`RISCO_FATAL` e manda testar pequeno; só fatal de lei, segredo ou
dado pessoal veta recomendação. Sem orçamento explícito, todos os
candidatos não dominados vão ao juiz.

## Plugins opt-in
Plugin declara permissões no manifesto (`PluginManifest`). Permissão
livre ou com registro declarada já nasce concedida; passo irreversível
entra quando o dono concede. Permissão de trilho permanente nunca é
concedida por manifesto.

## O que nunca se remove, e por quê
- **Segredo/credencial**: vazou, não volta.
- **Dado pessoal de terceiro**: não é teu para expor.
- **Dinheiro, contato externo, publicação**: só com palavra expressa de quem responde por isso.
- **Ilegalidade**: fora sempre. Oportunidade boa não precisa de crime.
- **Destruição irreversível**: confirmação nomeada, sempre.
