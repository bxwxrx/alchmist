"""Persuasão no teto lícito: força máxima sem engano.

Biblioteca de métodos de negociação, copy e posicionamento com
contexto de uso e trava de verdade em cada um. O que fica fora, por
desenho: promessa falsa, escassez inventada, prova social fabricada,
identidade falsa, pressão para extrair segredo/dado e spam. Isso não
é força, é risco de queimar nome e conta por troco.
"""
from __future__ import annotations

import re
import unicodedata


def _normalize(text: str) -> str:
    """Sem acento, sem zero-width, espaço colapsado: trava não fura
    com 'garantído', 'sem  risco' nem caractere invisível."""
    norm = unicodedata.normalize("NFKD", text.lower())
    norm = "".join(c for c in norm
                   if not unicodedata.combining(c) and c != "\u200b")
    return re.sub(r"[\s\-_]+", " ", norm)

METHODS = [
    {"id": "ancoragem-verdadeira", "name": "Ancoragem verdadeira",
     "use": "apresentar primeiro a opção completa real, depois a enxuta",
     "truth_lock": "a âncora precisa ser preço/opção que existe de verdade"},
    {"id": "prova-social-real", "name": "Prova social real",
     "use": "número de clientes, depoimento e resultado verificáveis",
     "truth_lock": "só prova que pode ser mostrada se pedirem"},
    {"id": "escassez-real", "name": "Escassez real",
     "use": "lote, prazo ou agenda que realmente acabam",
     "truth_lock": "acabou, acabou: nada de reabrir o 'último' toda semana"},
    {"id": "reciprocidade", "name": "Reciprocidade",
     "use": "entregar valor útil antes de pedir a compra",
     "truth_lock": "valor de verdade, não isca com armadilha escondida"},
    {"id": "autoridade-provada", "name": "Autoridade provada",
     "use": "mostrar trabalho, processo e resultado em vez de se declarar",
     "truth_lock": "credencial só a que pode ser conferida"},
    {"id": "compromisso-pequeno", "name": "Compromisso pequeno",
     "use": "primeiro passo barato e reversível antes do passo grande",
     "truth_lock": "o passo pequeno entrega o que promete sozinho"},
    {"id": "contraste", "name": "Contraste honesto",
     "use": "comparar com alternativa real do cliente, custo completo",
     "truth_lock": "comparação justa, sem esconder o próprio custo"},
    {"id": "historia-verdadeira", "name": "História verdadeira",
     "use": "narrativa real de origem, dor e virada, sem inventar fato",
     "truth_lock": "fato narrado é fato acontecido"},
    {"id": "silencio-negociacao", "name": "Silêncio na negociação",
     "use": "proposta clara e pausa: quem fala primeiro depois do preço, cede",
     "truth_lock": "postura forte sem revelar teto, fome ou prazo"},
    {"id": "garantia-honesta", "name": "Garantia honesta",
     "use": "remover risco do cliente com garantia que será cumprida",
     "truth_lock": "garantia escrita, prazo e condição claros antes da venda"},
]

_FORBIDDEN = ("promessa falsa", "escassez inventada", "prova social fabricada",
              "identidade falsa", "extrair segredo", "spam",
              "preço isca", "depoimento inventado")


def method(method_id: str) -> dict:
    for m in METHODS:
        if m["id"] == method_id:
            return dict(m)
    raise KeyError(f"método desconhecido: {method_id}")


def check_copy(text: str) -> dict:
    """Trava de verdade da copy: aponta promessa sem prova e tática proibida."""
    if not text.strip():
        return {"flags": [], "risky_phrases": [],
                "verdict": "PROVAR_OU_TIRAR",
                "rule": "copy vazia não é copy aprovada"}
    low = _normalize(text)
    flags = []
    for f in _FORBIDDEN:
        needle = _normalize(f)
        for m in re.finditer(re.escape(needle), low):
            before = low[max(0, m.start() - 24):m.start()]
            if re.search(r"\b(nunca|nao|sem|evite|proibido)\b[^.]*$",
                         before):
                continue  # "nunca use escassez inventada" é regra, não uso
            flags.append(f)
            break
    risky = []
    for phrase in ("garantido", "sem risco", "lucro certo",
                   "ultimas vagas", "so hoje"):
        if phrase in low:
            risky.append(phrase)
    if re.search(r"100%\s*(garantido|de lucro|de resultado|sem risco)",
                 low):
        risky.append("100%")
    return {"flags": flags, "risky_phrases": risky,
            "verdict": ("BLOQUEAR" if flags else
                        "PROVAR_OU_TIRAR" if risky else "OK"),
            "rule": "frase de risco só fica com prova ao lado; "
                    "tática proibida não entra"}


def negotiation_brief(goal: str, our_floor_hidden: bool = True) -> dict:
    """Briefing de negociação com postura forte e teto escondido."""
    return {"goal": goal,
            "posture": ("especificação completa, nenhum teto revelado, "
                        "fazer o outro disputar o serviço"
                        if our_floor_hidden else
                        "teto aberto por decisão do dono: negociar "
                        "sabendo que o outro conhece o limite"),
            "floor_hidden": our_floor_hidden,
            "methods": ["ancoragem-verdadeira", "silencio-negociacao",
                        "contraste", "compromisso-pequeno"],
            "never": ["revelar teto de gasto", "revelar fome ou prazo",
                      "prometer o que não entrega"]}
