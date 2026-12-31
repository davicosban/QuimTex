"""Distribuição eletrônica de átomos e íons: \\distribuicao{ferro}, \\distribuicao{Fe^2+}."""
import re

from .nomes_pt import sem_acento
from .propriedades import ELEMENTOS, NOMES

NUMERO = {simbolo: z for z, simbolo in enumerate(NOMES, 1)}
# Ordem do diagrama de Linus Pauling: n + l crescente e, no empate, n crescente.
ORDEM = sorted(((n, l) for n in range(1, 8) for l in range(min(n, 4))), key=lambda s: (sum(s), s[0]))
GASES = (2, 10, 18, 36, 54, 86)
# Elementos que não seguem o diagrama, com os subníveis observados.
EXCECOES = {s: dict(re.findall(r"(\d[spdf])(\d+)", c)) for s, c in (par.split("=") for par in (
    "Cr=4s1,3d5 Cu=4s1,3d10 Nb=5s1,4d4 Mo=5s1,4d5 Ru=5s1,4d7 Rh=5s1,4d8 Pd=5s0,4d10 Ag=5s1,4d10 La=4f0,5d1 Ce=4f1,5d1 "
    "Gd=4f7,5d1 Pt=6s1,5d9 Au=6s1,5d10 Ac=5f0,6d1 Th=5f0,6d2 Pa=5f2,6d1 U=5f3,6d1 Np=5f4,6d1 Cm=5f7,6d1 Lr=6d0,7p1").split())}


def preencher(eletrons):
    niveis = {}
    for n, l in ORDEM:
        niveis[n, l] = min(eletrons, 4 * l + 2)
        eletrons -= niveis[n, l]
    return niveis


def distribuir(texto):
    """Elétrons por subnível, na ordem de energia: [("1s", 2), ("2s", 2)...]."""
    m = re.fullmatch(r"(.+?)\s*(?:\^?(\d*)([+-]))?", texto.strip())
    nome = m[1] if m else ""
    simbolo = nome if nome in NUMERO else ELEMENTOS.get(sem_acento(nome))
    if not simbolo:
        raise ValueError(f"Elemento não reconhecido: {nome}. Use o nome, o símbolo ou um íon, como ferro, Fe ou Fe^2+.")
    z, carga = NUMERO[simbolo], int(m[2] or 1) if m[3] else 0
    if m[3] == "-":
        if carga > 4 or z + carga > 118:
            raise ValueError(f"Confira a carga de {texto.strip()}.")
        niveis = preencher(z + carga)
    else:
        if carga >= z:
            raise ValueError(f"{texto.strip()} não tem elétrons para distribuir.")
        niveis = preencher(z)
        niveis.update({(int(s[0]), "spdf".index(s[1])): int(q) for s, q in EXCECOES.get(simbolo, {}).items()})
        cerne = preencher(max((g for g in GASES if g < z), default=0))
        for _ in range(carga):                          # sai primeiro da camada mais externa: no Fe^2+, do 4s e não do 3d
            valencia = [s for s in niveis if niveis[s] > cerne[s]]
            niveis[max(valencia or [s for s in niveis if niveis[s]])] -= 1
    return [(f"{n}{'spdf'[l]}", q) for (n, l), q in niveis.items() if q]


def distribuicao(texto):
    return r"$" + r"\;\allowbreak ".join(rf"\mathrm{{{s}}}^{{{q}}}" for s, q in distribuir(texto)) + "$"
