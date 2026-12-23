# Plugins e extensão

Juiz, atacante, defensor e recombinador são plugáveis. O motor não
precisa ser reescrito para ficar mais forte.

```python
from alchmist import Candidate, run_arena
from alchmist.core import Verdict

def meu_juiz(c, ctx):
    return Verdict("meu-juiz", {"impacto": 8, "viabilidade": 7,
                   "robustez": 6, "custo": 5, "velocidade": 7},
                   fatal="", note="por quê")

def meu_atacante(foe, c, ctx):
    return f"ataque de {foe.id} em {c.id}: premissa sem fonte"

out = run_arena("tarefa", [Candidate("a", "A", "10 [C]")],
                judges=[meu_juiz], attacker=meu_atacante)
```

Manifesto de permissões: ver `alchmist/freedom.py` e `docs/FREEDOM.md`.
Plugin declara o que quer acessar. Nada de telemetria escondida.

Próximos degraus: juízes de famílias diferentes, replay
determinístico, visualização da arena e do placar, integração com
harness de agente e métricas de calibração do painel.
