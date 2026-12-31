"""Equações com conservação de massa e carga e solução estequiométrica única."""
import math
from fractions import Fraction
import re
from collections import Counter

ELEMENTOS = set("""H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni
Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd
Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U
Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og""".split())


def _grupo(formula):
    pilha = [Counter()]
    i = 0
    while i < len(formula):
        if formula[i] == "(":
            pilha.append(Counter())
            i += 1
            continue
        m = re.compile(r"([A-Z][a-z]?|\))([1-9][0-9]{0,3})?").match(formula, i)
        if not m or not (m[1] in ELEMENTOS or m[1] == ")" and len(pilha) > 1 and pilha[-1]):
            raise ValueError(f"Fórmula inválida: {formula}. Confira os símbolos e os índices.")
        grupo = pilha.pop() if m[1] == ")" else {m[1]: 1}
        for elemento, total in grupo.items():
            pilha[-1][elemento] += total * int(m[2] or 1)
        i = m.end()
    if len(pilha) != 1 or not pilha[0]:
        raise ValueError("Confira as fórmulas e os parênteses da equação.")
    return pilha[0]


def analisar(formula):
    """Aceita Fe^2+, Cl-, SO4^2-, estados físicos e água de cristalização."""
    s = ''.join(formula.split())
    if len(s)>512:
        raise ValueError("Fórmula muito longa.")
    estado = re.search(r'\((?:aq|s|l|g)\)$', s)
    fim = estado[0] if estado else ''
    if fim:
        s = s[:-len(fim)]
    carga = 0
    sinal = re.search(r'(?:\^([1-9]\d*)?)?([+-])$', s)
    if sinal:
        carga = int(sinal[1] or 1) * (1 if sinal[2]=='+' else -1)
        s = s[:sinal.start()]
    if s=='e' and carga==-1:
        return Counter(), -1, 'e^-'
    partes = re.split(r'[·.*]',s)
    total = _grupo(partes[0])
    for parte in partes[1:]:
        n = re.match(r'[1-9]\d{0,3}', parte)
        mult = int(n[0]) if n else 1
        for e,q in _grupo(parte[n.end() if n else 0:]).items():
            total[e] += q*mult
    sufixo = '^'+(str(abs(carga)) if abs(carga)>1 else '')+sinal[2] if carga else ''
    return total, carga, ' * '.join(partes)+sufixo+fim


def atomos(formula):
    return analisar(formula)[0]


def proporcoes(matriz):
    """Eliminação de Gauss exata. Exige uma só variável livre."""
    colunas = len(matriz[0])
    pivos = []
    for col in range(colunas):
        linha = len(pivos)
        k = next((i for i in range(linha, len(matriz)) if matriz[i][col]), None)
        if k is None:
            continue
        matriz[linha], matriz[k] = matriz[k], matriz[linha]
        divisor = matriz[linha][col]
        base = matriz[linha] = [x / divisor for x in matriz[linha]]
        for i, outra in enumerate(matriz):
            fator = outra[col]
            if i != linha and fator:
                matriz[i] = [x - fator*y for x,y in zip(outra, base)]
        pivos.append(col)
    if len(pivos) != colunas-1:
        return []
    livre = next(i for i in range(colunas) if i not in pivos)
    valores = [Fraction(1)] * colunas
    for i, col in enumerate(pivos):
        valores[col] = -matriz[i][livre]
    fator = math.lcm(*(x.denominator for x in valores))
    return [int(x*fator) for x in valores]


def balancear(texto):
    lados = re.split(r"->|→|=", texto.replace(" ", ""))
    if len(lados) != 2 or len(texto) > 512 or texto.count("+") > 30:
        raise ValueError("Use uma equação como H2 + O2 -> H2O.")
    reagentes, produtos = (re.split(r"\+(?!\+|$|\((?:aq|s|g|l)\))", lado) for lado in lados)
    especies, contagens = [], []
    for item in reagentes + produtos:
        c,carga,saida = analisar(item)
        if carga:
            c["carga"] = carga
        especies.append(saida)
        contagens.append(c)
    n = len(reagentes)
    matriz = [[Fraction(c[e] if j < n else -c[e]) for j,c in enumerate(contagens)]
              for e in sorted(set().union(*contagens))]
    if not matriz or all(k=="carga" for c in contagens for k in c):
        raise ValueError("Informe ao menos uma espécie com átomos.")
    valores = proporcoes(matriz)
    if not valores or min(valores) <= 0:
        raise ValueError("A equação não tem um único balanceamento positivo. Confira as espécies.")
    termos = [("" if x == 1 else f"{x} ") + s for x,s in zip(valores, especies)]
    return " + ".join(termos[:n]) + " -> " + " + ".join(termos[n:])
