"""Mecanismos com setas curvas: \\mecanismo{HO^-@1 + H3C!1-@2Br!2 -> HO-CH3 + Br^-}.

@1 marca de onde sai a seta 1 e !1 aonde ela chega. A marca vale para o átomo ou a ligação que vem antes dela.
"""
import re
from itertools import product

from . import reacao
from .linear import GRUPO, digitada, linear

MARCA = re.compile(r"([@!])(\d+)")
PARTE = re.compile(rf"(?P<atomo>{GRUPO})|(?P<ligacao>=-|[-=≡])|{MARCA.pattern}|.", re.S)


def desenhada(termo):
    return bool(MARCA.search(termo)) or digitada(termo)


def compostos(texto):
    return {n for n in reacao.compostos(texto, 0) if not desenhada(n)}


def separar(termo):
    """A estrutura sem as marcas e as marcas: (sinal, número, ponto). Ponto é ("a", n), o átomo n, ou ("b", n), a ligação que chega nele."""
    limpo, marcas, atomos, ponto = "", [], 0, None
    for m in PARTE.finditer(termo):
        if m[4]:
            if not ponto:
                raise ValueError(f"{m[0]} precisa vir logo depois de um átomo ou de uma ligação.")
            marcas.append((m[3], m[4], ponto))
            continue
        limpo += m[0]
        if m["atomo"]:
            ponto, atomos = ("a", atomos), atomos + 1
        elif m["ligacao"]:
            ponto = "b", atomos
        elif not m[0].isspace():
            ponto = None
    return limpo, marcas


def montar(texto, desenho):
    pontas = {"@": {}, "!": {}}
    termos = []

    def item(nome):
        if not desenhada(nome):
            return desenho(nome)
        limpo, marcas = separar(nome)
        termos.append(nome)
        nomes = {p: f"q{len(termos)}{p[0]}{p[1]}" for _, _, p in marcas}
        pares = {p: f"<{n}>" for sinal, n, p in marcas if sinal == "@" and p[0] == "a"}
        livres = {}
        corpo = linear(limpo, nomes, pares, livres)
        for sinal, n, p in marcas:
            if n in pontas[sinal]:
                raise ValueError(f"{sinal}{n} aparece duas vezes. Use um número para cada seta.")
            pontas[sinal][n] = len(termos), nomes[p], livres[p], p[0]
        return corpo

    saida = reacao.montar(texto, item, 0)
    if solta := sorted(pontas["@"].keys() ^ pontas["!"].keys(), key=int):
        raise ValueError(f"A seta {solta[0]} precisa de @{solta[0]}, de onde ela sai, e de !{solta[0]}, aonde chega.")
    if not pontas["@"]:
        raise ValueError("Marque as setas: @1 depois do átomo ou da ligação de onde os elétrons saem e !1 aonde chegam.")
    setas = []
    for n, (t1, de, livres1, tipo) in pontas["@"].items():
        t2, ate, livres2, _ = pontas["!"][n]
        if de == ate:
            raise ValueError(f"A seta {n} sai e chega no mesmo lugar.")
        if t2 < t1:                                               # vem da direita: chega pela diagonal da direita
            livres2 = [(180 - a) % 360 if a % 90 else a for a in livres2]
        # os lados mais parecidos; empatando, por cima
        a, b = min(product(livres1, livres2), key=lambda ab: (abs(ab[0] - ab[1]) + 40 * (livres1.index(ab[0]) + livres2.index(ab[1]))))
        saida = saida.replace(f"<{n}>", str(a))
        folga = 4 if tipo == "a" else 2                          # passa por fora do par de elétrons
        setas.append(rf"\draw[shorten <={folga}pt,shorten >=2pt]({de}.{a})to[out={a},in={b},min distance=14pt]({ate}.{b});")
    # as setas não ocupam espaço: a haste invisível reserva o lugar delas
    haste = r"\rule[-3.6em]{0pt}{6.8em}" if any("out=270" in s for s in setas) else r"\rule[-2.2em]{0pt}{5.4em}"
    return haste + saida + rf"\chemmove{{{''.join(setas)}}}"
