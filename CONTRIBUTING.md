# Contribuir

O Alchmist foi feito para ser elevado. Se tu constróis, entra com prova.

## Jeitos de elevar
- **Juiz novo**: callable `(Candidate, ctx) -> Verdict`. Modelo local, regra, API sua.
- **Atacante/defensor novo**: callable `(foe, candidate, ctx) -> str`.
- **Recombinador novo**: callable `(champion, vice) -> Candidate`.
- **Métrica de placar nova**, integração com harness de agente ou visualização.

## Regras da casa
1. Liberdade com trilho mínimo: padrão é permitir. Restrição nova só com
   dano irreversível nomeado. Ver `docs/FREEDOM.md`.
2. Número sem fonte não entra como fato. Etiquete: `[F:id] [B] [C] [P]`.
3. Teste verde ou não entra: `python3 tests/run_tests.py`.
4. Zero dependência nova sem justificativa e versão pinada.
5. Plugin declara permissões no manifesto; nada de telemetria escondida.
6. Fato, hipótese e recomendação separados. Número citado é o medido.

## Rodar
```bash
python3 -m alchmist demo
python3 tests/run_tests.py
```
