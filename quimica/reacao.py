"""Reações com estruturas: \\reacao{etanol + ácido etanoico <=>[H2SO4][calor] etanoato de etila + água}."""
import re

from .nomes_pt import sem_acento
from .propriedades import especie

SETA = re.compile(r"\s*(<=>|<->|->|⇌|↔|→)\s*(?:\[([^\[\]]*)\])?\s*(?:\[([^\[\]]*)\])?\s*")
SETAS = {"⇌": "<=>", "↔": "<->", "→": "->"}
# Numa reação, "cloro" é o gás, e não o átomo.
DIATOMICOS = dict(hidrogenio="H2", nitrogenio="N2", oxigenio="O2", fluor="F2", cloro="Cl2", bromo="Br2", iodo="I2")
ESPECIAIS = {"Δ": r"$\Delta$", "°": r"\textdegree{}", "$": r"\$", "&": r"\&", "_": r"\_", "^": r"\^{}", "~": r"\~{}"}


def formula(nome):
    dados = especie(DIATOMICOS.get(sem_acento(nome), nome))
    return dados and dados["formula"]


def ler(texto, minimo=1):
    """Lados com pares (coeficiente, nome) e, entre eles, setas (tipo, acima, abaixo)."""
    partes = SETA.split(texto.strip())
    if len(partes) < 1 + 4 * minimo:
        raise ValueError("Falta a seta. Use uma reação como etanol -> eteno + água.")
    lados = []
    for lado in partes[::4]:
        termos = [re.fullmatch(r"(?:(\d+)\s+)?(\S.*)", t.strip()) for t in re.split(r"\s\+(?=\s|$)|^\+\s", lado)]
        if not all(termos):
            raise ValueError("Falta um composto ao lado de um sinal + ou de uma seta.")
        lados.append([(t[1] or "", t[2]) for t in termos])
    setas = [(SETAS.get(t, t), acima or "", abaixo or "") for t, acima, abaixo in zip(*(partes[i::4] for i in (1, 2, 3)))]
    return lados, setas


def compostos(texto, minimo=1):
    """Nomes que precisam de estrutura. Uma reação incompleta não tem nenhum; o erro aparece em montar."""
    try:
        return {nome for lado in ler(texto, minimo)[0] for _, nome in lado if not formula(nome)}
    except ValueError:
        return set()


def condicao(texto):
    itens = []
    for item in filter(None, map(str.strip, texto.split(","))):
        itens.append(formula(item) if re.match("[A-Z]", item) and formula(item)
                     else "".join(ESPECIAIS.get(c, c) for c in item))
    return r"{\hspace{.6em}\text{" + ", ".join(itens) + r"}\hspace{.6em}}" if itens else ""


def montar(texto, desenho, minimo=1):
    """`desenho` recebe um nome e devolve o chemfig. Cada estrutura (\\folhaitem) fica centrada na altura da seta."""
    lados, setas = ler(texto, minimo)
    saida = []
    for i, lado in enumerate(lados):
        if i:
            tipo, acima, abaixo = setas[i-1]
            saida.append(rf"\mbox{{\ce{{{tipo}[{condicao(acima) or r'{\hspace{2.5em}}'}][{condicao(abaixo)}]}}}}")
        termos = []
        for n, nome in lado:
            corpo = formula(nome) or rf"\folhaitem{{{desenho(nome)}}}"
            termos.append((n + r"\," if n else "") + corpo)
        saida.append(r"\penalty200\ $+$\nobreak\ ".join(termos))
    # lado, seta, lado, seta, lado: a linha nova começa pela seta
    return saida[0] + "".join((r"\ " if i % 2 else r"\penalty500\ ") + s for i, s in enumerate(saida[1:], 1))
