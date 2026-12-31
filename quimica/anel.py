"""Anéis com substituintes digitados: \\quimica{benzeno(1-R)(4-OH)}. A posição 1 fica no alto e a contagem segue o relógio."""
import re
from difflib import get_close_matches
from math import cos, radians

from .linear import ORDEM, ligacao, ligar, vertice, virado
from .nomes_pt import sem_acento

# nome sem hífen -> (tamanho, ligações duplas pela posição em que começam, heteroátomo na posição 1)
ANEIS = {"benzeno": (6, (1, 3, 5), ""), "piridina": (6, (1, 3, 5), "N"), "piperidina": (6, (), "N"),
         "pirrol": (5, (2, 4), "N"), "furano": (5, (2, 4), "O"), "tiofeno": (5, (2, 4), "S"),
         "ciclopentadieno": (5, (1, 3), "")}
for n, prefixo in enumerate(("prop", "but", "pent", "hex", "hept", "oct"), 3):
    ANEIS[f"ciclo{prefixo}ano"] = n, (), ""
    ANEIS[f"ciclo{prefixo}eno"] = n, (1,), ""
VALENCIA = {"": 4, "N": 3, "O": 2, "S": 2}
FORMA = re.compile(r"\s*([^\W\d_]+(?:-[^\W\d_]+)*)\s*((?:\(\s*\d*\s*(?:=-|[-=≡])\s*[A-Z][^()]*\)\s*)+)")


def com_anel(texto):
    """benzeno(1-R), e não um nome como bis(2-etilhexil): depois da ligação vem um símbolo, em maiúscula."""
    return bool(FORMA.fullmatch(texto))


def anel(texto):
    nome, ramos = FORMA.fullmatch(texto).groups()
    chave = re.sub("^cicloex", "ciclohex", sem_acento(nome).replace("-", ""))
    if chave not in ANEIS:
        perto = get_close_matches(chave, ANEIS, n=1, cutoff=.72)
        if perto:
            raise ValueError(f"Não conheço o anel “{nome}”. Você quis dizer “{perto[0]}”?")
        raise ValueError(f"Não conheço o anel “{nome}”. Use benzeno, piridina, piperidina, pirrol, furano, tiofeno, "
                         "ciclopentadieno ou de ciclopropano a ciclo-octano (e -eno).")
    n, duplas, hetero = ANEIS[chave]
    grupos = {p: [] for p in range(1, n + 1)}
    for ramo in re.findall(r"\(([^()]*)\)", ramos):
        posicao, resto = re.fullmatch(r"\s*(\d*)(.*)", ramo).groups()
        posicao = int(posicao or 1)
        if posicao not in grupos:
            raise ValueError(f"O anel {nome} tem posições de 1 a {n}; não há a {posicao}.")
        cadeia, i = [], 0
        while i < len(resto):
            ordem, grupo, i = ligar(resto, i)
            cadeia.append((ordem, grupo))
        grupos[posicao].append(cadeia)

    def dupla(p):
        return (p - 1) % n + 1 in duplas

    alto = 90 + (180 / n if n in (4, 8) else 0)                  # quadrado e octógono ficam com um lado na horizontal
    passo = 360 / n

    def escrever(p):
        """O vértice p e o que está preso nele."""
        fora = (alto - passo * (p - 1)) % 360
        atomo = hetero if p == 1 else ""
        usadas = 2 + dupla(p) + dupla(p - 1) + sum(c[0][0] for c in grupos[p])
        if usadas > VALENCIA[atomo]:
            raise ValueError(f"Ligações demais na posição {p} do anel {nome}.")
        saida = r"\chemabove{N}{H}" if atomo == "N" and usadas == 2 else atomo
        for k, cadeia in enumerate(grupos[p]):
            angulo = fora + (30 - 60 * k if len(grupos[p]) == 2 else 0)
            desvio = -60 if cos(radians(angulo)) >= -.01 else 60          # a cadeia dobra para o lado de fora
            saida, ponta = saida + "(", (atomo, "")
            for j, (ordem, grupo) in enumerate(cadeia):
                a = round(angulo + desvio * (j % 2), 1)
                # na ponta o grupo aparece como foi escrito, CH3 inclusive; só C vira um traço
                novo = virado(grupo, a) if j == len(cadeia) - 1 and grupo != "C" and "*" not in grupo else vertice(grupo)
                saida += ligacao(ordem, f"{a:g}", ponta, novo)
                ponta = novo
            saida += ")"
        return saida

    # Começa na posição 2: a volta termina num vértice sem letra, e a última ligação o encontra em cheio.
    saida = escrever(2)
    for p in range(2, n + 2):
        lado = f"{(alto - passo * (p - 1) - passo / 2 - 90) % 360:.4g}"
        q = p % n + 1
        saida += ("=_" if dupla(p) else "-") + f"[:{lado}]" + (escrever(q) if q != 2 else "")
    folga = "[bond offset=1pt]" if "*" in texto else ""
    return rf"\chemfig{folga}{{{saida}}}"
