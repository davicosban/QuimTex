"""Projeções de Newman, de Fischer e em cadeira, com os grupos digitados."""
import re
from math import cos, radians, sin

from .linear import GRUPO, atomo, conferir, virado

CONFORMACAO = {"anti": 180, "alternada": 180, "gauche": 60, "eclipsada": 0}


def grupos(texto):
    lista = [g for g in re.split(r"[\s,;]+", texto.strip()) if g]
    for g in lista:
        if not re.fullmatch(GRUPO, g) or "*" in g:
            raise ValueError(f"Não entendi o grupo “{g}”. Escreva como H, OH, CH3 ou R.")
        conferir(g)
    return lista


def newman(texto):
    """CH3 H H / CH3 H H / 60: os três da frente, os três de trás, em sentido horário, e o ângulo entre os primeiros."""
    partes = texto.split("/")
    if len(partes) not in (2, 3) or any(len(grupos(p)) != 3 for p in partes[:2]):
        raise ValueError("Escreva três grupos da frente e três de trás, como CH3 H H / CH3 H H. Depois de outra / vai o ângulo ou anti, gauche ou eclipsada.")
    giro = partes[2].strip().lower().rstrip("°") if len(partes) == 3 else "anti"
    if giro not in CONFORMACAO and not re.fullmatch(r"-?\d{1,3}", giro):
        raise ValueError(f"Não entendi “{giro}”. Use um ângulo em graus ou anti, gauche ou eclipsada.")
    giro = CONFORMACAO[giro] if giro in CONFORMACAO else int(giro)
    longe = 0
    if min(giro % 120, -giro % 120) < 18:                        # eclipsada: os grupos de trás saem um pouco do lugar para aparecer
        giro, longe = round(giro / 120) * 120 - 18, .4
    saida = r"\begin{tikzpicture}[line cap=round]\draw (0,0) circle (.55);"
    for raio, inicio, fim, texto in ((0, 90, 1.05, partes[0]), (.55, 90 - giro, 1.05 + longe, partes[1])):
        for k, g in enumerate(grupos(texto)):
            a = (inicio - 120 * k) % 360
            x, y = cos(radians(a)), sin(radians(a))
            nome, eixo = virado(g, 90 if abs(x) < .3 else a)
            # a ligação chega no átomo certo: o resto do grupo fica para o lado, sem deslocar
            pedacos = re.findall(r"[A-Z][^A-Z]*", nome)
            antes, alvo, depois = "".join(pedacos[:eixo-1]), pedacos[eixo-1], "".join(pedacos[eixo:])
            saida += (rf"\draw ({raio*x:.3f},{raio*y:.3f})--({fim*x:.3f},{fim*y:.3f});"
                      rf"\node[inner sep=0pt] (g) at ({(fim+.27)*x:.3f},{(fim+.27)*y:.3f}) {{$\mathrm{{{alvo}}}$}};")
            for lado, oposto, resto in (("west", "east", antes), ("east", "west", depois)):
                if resto:
                    saida += rf"\node[inner sep=0pt,anchor=base {oposto}] at (g.base {lado}) {{$\mathrm{{{resto}}}$}};"
    return saida + r"\fill (0,0) circle (.04);\end{tikzpicture}"


def fischer(texto):
    """CHO, H-OH, HO-H, CH2OH: o grupo de cima, uma linha esquerda-direita por carbono e o grupo de baixo."""
    linhas = [l.strip() for l in re.split(r"[,;]", texto) if l.strip()]
    centro = [re.fullmatch(rf"({GRUPO})\s*-\s*({GRUPO})", l) for l in linhas[1:-1]]
    if len(linhas) < 3 or not all(centro):
        raise ValueError("Escreva de cima para baixo, separando por vírgulas: CHO, H-OH, CH2OH. No meio vão os grupos da esquerda e da direita.")
    (cima, eixo), (baixo, fim) = (atomo(*grupos(l)) if len(grupos(l)) == 1 else ("", 0) for l in (linhas[0], linhas[-1]))
    if not eixo or not fim:
        raise ValueError("Em cima e embaixo vai um grupo só, como CHO e CH2OH.")
    saida = f"{cima}-[6,,{eixo}]"
    for m in centro:
        for direcao, g in zip((4, 0), m.groups()):
            nome, a = virado(*grupos(g), 45 * direcao)
            saida += f"(-[{direcao},,,{a}]{nome})"
        saida += "-[6]"
    return rf"\chemfig{{{saida.removesuffix('-[6]')}-[6,,,{fim}]{baixo}}}"


# Ligações do anel, da ponta esquerda (posição 4), pela frente, até a direita (1) e de volta por trás.
VOLTA = ((4, -50), (3, 10), (2, -10), (1, 130), (6, 190), (5, 170))
EQUATORIAL = {4: 190, 3: 170, 2: -50, 1: 10, 6: -10, 5: 130}


def cadeira(texto):
    """1-OH eq, 4-CH3 ax: posição, grupo e axial ou equatorial. A posição 1 é a ponta direita e a 4, a esquerda."""
    achados, usados = {p: [] for p in EQUATORIAL}, set()
    resto = re.sub(rf"([1-6])\s*-?\s*({GRUPO})\s*(ax|eq)[a-z]*\b\.?", lambda m: achados[int(m[1])].append((m[3], *grupos(m[2]))) or "", texto)
    if resto.strip(" ,;"):
        raise ValueError(f"Não entendi “{resto.strip(' ,;')}”. Escreva a posição, de 1 a 6, o grupo e ax ou eq: 1-OH eq, 4-CH3 ax.")
    saida = ""
    for p, lado in VOLTA:
        for tipo, g in achados[p]:
            if (p, tipo) in usados:
                raise ValueError(f"A posição {p} tem dois grupos em {tipo}.")
            usados.add((p, tipo))
            angulo = EQUATORIAL[p] if tipo == "eq" else 90 if p % 2 == 0 else -90
            nome, a = virado(g, angulo)
            saida += f"(-[:{angulo},{'.7' if tipo == 'eq' else '.9'},,{a}]{nome})"
        saida += f"-[:{lado}]"
    return rf"\chemfig{{{saida}}}"


PROJECOES = {"newman": newman, "fischer": fischer, "cadeira": cadeira}
