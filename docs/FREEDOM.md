# Liberdade com trilho mínimo

Restrição artificial perde oportunidade. Padrão é permitir e explorar.
Restrição só onde há dano irreversível: dinheiro, contato externo,
publicação, segredo, dado pessoal ou ilegalidade.

## Modos
- **explore**: sandbox livre. Local e reversível roda sem perguntar.
- **build**: construção com registro no ledger.
- **execute**: aprovação só no passo irreversível; o resto flui.

## Evidência é selo, não trava
Experimento sem prova roda rotulado `DADO_FALTANTE`. O selo rebaixa a
confiança e o placar cobra depois; a exploração não para.

## Plugins opt-in
Plugin declara permissões no manifesto (`PluginManifest`). Quem usa
concede por permissão. Permissão de trilho permanente nunca é concedida
por manifesto.

## O que nunca se remove, e por quê
- **Segredo/credencial**: vazou, não volta.
- **Dado pessoal de terceiro**: não é teu para expor.
- **Dinheiro, contato externo, publicação**: só com palavra expressa de quem responde por isso.
- **Ilegalidade**: fora sempre. Oportunidade boa não precisa de crime.
- **Destruição irreversível**: confirmação nomeada, sempre.
