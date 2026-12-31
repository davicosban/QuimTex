"""Estruturas digitadas ligação por ligação: H-C=-C-H, R-C(-R)-R.

\\estrutura mostra todos os átomos, em ângulos retos; \\quimica desenha em bastão.
"""
import re

from .balanco import ELEMENTOS

GRUPO = r"(?:[A-Z][a-z]?\d*'*)+(?:\^\d*[+-])?\*?"
LIGACAO = re.compile(rf"\s*(=-|≡|-|=)\s*({GRUPO})\s*")
RAMO = re.compile(r"\(([^()]*)\)\s*")
ORDEM = {"-": 1, "=": 2, "=-": 3, "≡": 3}
AJUDA = "Use - (simples), = (dupla) e =- (tripla) entre os átomos, como H-C=-C-H. Ramos vão entre parênteses."


def digitada(texto):
    """H-C=-C-H ou NH4^+, e não um nome: nomes têm letras minúsculas seguidas, e siglas como TNT não têm ligações."""
    return bool(re.match(rf"\s*{GRUPO}\s*(?:[-=≡(]|$)", texto) and re.search(r"[-=≡^]", texto)
                and not re.search(r"[^\W\d_A-Z]{2}", texto))


def ligar(texto, i):
    m = LIGACAO.match(texto, i)
    if not m:
        raise ValueError(f"Não entendi “{texto[i:i + 8]}”. {AJUDA}")
    return ORDEM[m[1]], conferir(m[2]), m.end()


def conferir(grupo):
    for s in re.findall(r"[A-Z][a-z]?", grupo):
        if s not in ELEMENTOS and s not in ("R", "X"):          # ramificação e halogênio genéricos
            raise ValueError(f"Elemento desconhecido: {s}.")
    return grupo


def ler(texto):
    """A cadeia: [(ordem da ligação com o anterior, grupo, [ramos])]. Um ramo é uma lista de (ordem, grupo)."""
    texto = texto.strip()
    m = re.match(GRUPO, texto)
    if not m:
        raise ValueError(f"A estrutura começa por um átomo. {AJUDA}")
    cadeia, i = [(0, conferir(m[0]), [])], m.end()
    while i < len(texto):
        if m := RAMO.match(texto, i):
            ramo, j = [], 0
            while j < len(m[1]) or not ramo:
                ordem, grupo, j = ligar(m[1], j)
                ramo.append((ordem, grupo))
            cadeia[-1][2].append(ramo)
            i = m.end()
        elif texto[i] == "(":
            raise ValueError("Confira os parênteses: um ramo não pode ter outro dentro dele.")
        else:
            ordem, grupo, i = ligar(texto, i)
            cadeia.append((ordem, grupo, []))
    return cadeia


def atomo(grupo):
    """O grupo em chemfig e a posição do átomo de onde sai a ligação: em CH3 e H3C é o C."""
    simbolos = re.findall(r"[A-Z][a-z]?", grupo)
    texto = re.sub(r"\^(\d*[+-])", r"^{\1}", re.sub(r"(?<=[A-Za-z])(\d+)", r"_{\1}", grupo))
    pesados = [n for n, s in enumerate(simbolos, 1) if s != "H"] or [1]
    return texto, pesados[-1 if grupo[0] == "H" or grupo in ("O2N", "OHC", "NC") else 0]      # HOOC e H3CO ligam pelo último


def linear(texto, nomes={}, pares={}, livres=None):
    """Todos os átomos: a cadeia na horizontal e os ramos para cima, para baixo e, no primeiro átomo, à esquerda.

    Para as setas dos mecanismos: `nomes` dá nome a átomos ("a", n) e ligações ("b", n), `pares` diz em que ângulo
    desenhar um par de elétrons e `livres` recebe os ângulos por onde uma seta pode sair ou chegar, do melhor ao pior.
    """
    total = 0

    def escrever(grupo, *usados):
        nonlocal total
        parte, eixo = atomo(grupo)
        ponto, total = ("a", total), total + 1
        if ponto in nomes:
            partes = re.findall(r"[A-Z][^A-Z]*", parte)
            usados += (180,) * (eixo > 1) + (0,) * (eixo < len(partes))
            livres[ponto] = [a for a in (90, 270, 180, 0) if a not in usados] + [135, 225, 45, 315]
            alvo = partes[eixo - 1]
            if ponto in pares:
                alvo = re.sub("^[A-Z][a-z]?", lambda m: rf"\charge{{{pares[ponto]}=\:}}{{{m[0]}}}", alvo)
            partes[eixo - 1] = f"@{{{nomes[ponto]}}}" + alvo
            parte = "|".join(partes)
        return parte, eixo

    def ligar_em(vertical):
        ponto = "b", total
        if ponto not in nomes:
            return ""
        livres[ponto] = [0, 180] if vertical else [90, 270]
        return f"@{{{nomes[ponto]}}}"

    if "*" in texto:
        raise ValueError("O * marca um carbono só no \\quimica.")
    saida = ""
    cadeia = ler(texto)
    for n, (ordem, grupo, ramos) in enumerate(cadeia):
        marca = ligar_em(False)
        parte, eixo = escrever(grupo, *(180,) * (n > 0), *(0,) * (n < len(cadeia) - 1), *(90, 270, 180)[:len(ramos)])
        saida += " -=~"[ordem].strip() + (f"[{marca}]" if marca else "") + parte
        if len(ramos) > (2 if n else 3):
            raise ValueError("Ramos demais: cada átomo aceita dois, e o primeiro aceita três.")
        for direcao, ramo in zip((2, 6, 4), ramos):
            saida, ponta = saida + "(", eixo
            for k, (o, g) in enumerate(ramo):
                marca = ligar_em(direcao != 4)
                parte, novo = escrever(g, (45 * direcao + 180) % 360, *(45 * direcao,) * (k < len(ramo) - 1))
                saida += " -=~"[o] + f"[{marca}" + (f"{direcao}]" if direcao == 4 else f"{direcao},,{ponta},{novo}]") + parte
                ponta = novo
            saida += ")"
    return rf"\chemfig[atom sep=2.5em]{{{saida}}}"


# Ângulos dos ramos num vértice de cima, conforme a cadeia entra e sai dele. No de baixo, troca o sinal.
LEQUE = {(1, 1): ((90,), (120, 60)), (1, 0): ((-30,), (90, -30), (120, 60, -30)), (0, 1): ((210,), (90, 210), (120, 60, 210))}


def vertice(grupo):
    """Texto do vértice e posição do átomo de onde sai a ligação."""
    if re.fullmatch(r"CH?\d*\*", grupo):
        return r"{\color{red}\bullet}", ""
    if re.fullmatch(r"CH?\d*", grupo):
        return "", ""
    return atomo(grupo.rstrip("*"))


def virado(grupo, angulo):
    """Como atomo(), com o átomo da ligação do lado dela: à esquerda, NO2 vira O2N e CH2OH vira HOH2C; à direita, o contrário."""
    escrito = {"O2N": "NO2", "OHC": "CHO", "NC": "CN"}.get(grupo, grupo)
    unidades, antes = [], ""                                     # [átomo, seus hidrogênios, carga], a partir da ligação
    for simbolo, numero, carga in re.findall(r"([A-Z][a-z]?)(\d*'*)(\^\d*[+-])?", escrito):
        if simbolo != "H":
            unidades.append([simbolo + numero, antes, carga])
            antes = ""
        elif unidades and not unidades[-1][1]:
            unidades[-1][1:] = "H" + numero, carga
        else:
            antes = "H" + numero
    if angulo % 180 == 90 or not unidades:
        return atomo(grupo)
    if escrito[0] == "H":
        unidades.reverse()
    if 90 < angulo % 360 < 270:
        texto = "".join(h + a + c for a, h, c in reversed(unidades))
        return atomo(texto)[0], len(re.findall("[A-Z]", texto))
    return atomo("".join(a + h + c for a, h, c in unidades))[0], 1


def ligacao(ordem, angulo, antes, depois):
    opcoes = f":{angulo},,{antes[1]},{depois[1]}".rstrip(",")
    return " -=~"[ordem] + f"[{opcoes}]" + depois[0]


def bastao(texto):
    """Cada C é um vértice, sem os hidrogênios; C* ganha um ponto vermelho. Os outros átomos aparecem."""
    cadeia = ler(texto)
    ordens = [o for o, _, _ in cadeia] + [0]
    for n, (_, grupo, ramos) in enumerate(cadeia):
        if re.fullmatch(r"CH?\d*\*?", grupo) and ordens[n] + ordens[n + 1] + sum(r[0][0] for r in ramos) > 4:
            raise ValueError("Um carbono da estrutura tem mais de 4 ligações.")

    # Zigue-zague; em volta de uma tripla ou entre duas duplas a cadeia segue reta.
    angulos, a = [], 30
    for n in range(1, len(cadeia)):
        if n > 1 and not (3 in ordens[n - 1:n + 1] or ordens[n - 1:n + 1] == [2, 2]):
            a = -a
        angulos.append(a)
    if len(angulos) > 1 and len(set(angulos)) == 1:
        angulos = [0] * len(angulos)

    saida, antes = "", None
    for n, (ordem, grupo, ramos) in enumerate(cadeia):
        atual = vertice(grupo)
        saida += ligacao(ordem, angulos[n - 1], antes, atual) if n else atual[0]
        if ramos:
            leque = LEQUE.get((min(n, 1), int(n < len(cadeia) - 1)), ())
            if len(ramos) > len(leque):
                raise ValueError("Ramos demais em um átomo da estrutura.")
            lado = 1 if (angulos[n - 1] >= 0 if n else angulos[0] < 0) else -1
            for angulo, ramo in zip(leque[len(ramos) - 1], ramos):
                saida, ponta = saida + "(", atual
                desvio = -60 if angulo in (60, 90, 210) else 60
                for k, (o, g) in enumerate(ramo):
                    novo = vertice(g)
                    saida += ligacao(o, lado * (angulo + desvio * (k % 2)), ponta, novo)
                    ponta = novo
                saida += ")"
        antes = atual
    folga = "[bond offset=1pt]" if "*" in texto else ""      # encosta as ligações no ponto
    return rf"\chemfig{folga}{{{saida}}}"
