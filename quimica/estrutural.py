"""Estruturas bidimensionais e pares de elétrons para moléculas simples."""
from math import atan2, pi, cos, sin

VALENCIA = {'H':1,'B':3,'C':4,'Si':4,'N':5,'P':5,'O':6,'S':6,'F':7,'Cl':7,'Br':7,'I':7}
COMUNS = dict(H2O='O', CO2='O=C=O', NH3='N', CH4='C', H2='[H][H]', N2='N#N',
              HCl='Cl', H2S='S', HF='F', Cl2='ClCl', F2='FF', C2H4='C=C', C2H2='C#C',
              H2O2='OO', CH2O='C=O', O2='O=O', C2H6='CC')


def geometria(smiles, completa=False):
    from indigo import Indigo
    i = Indigo()
    m = i.loadMolecule(smiles)
    m.dearomatize()
    if completa:
        m.unfoldHydrogens()
    if m.countAtoms() > (40 if completa else 120) or m.countComponents() != 1:
        raise ValueError("Escolha uma única molécula menor para este desenho.")
    m.layout()
    pontos = [[a.symbol(), *a.xyz()[:2], a.charge(), a.countImplicitHydrogens()] for a in m.iterateAtoms()]
    ligacoes = [[b.source().index(), b.destination().index(), b.bondOrder()] for b in m.iterateBonds()]
    return pontos, ligacoes


def tracar(pontos, ligacoes):
    vizinhos = [[] for a in pontos]
    ordem = [0]*len(pontos)
    linhas = [r'\begin{tikzpicture}[baseline=(current bounding box.center),x=10mm,y=10mm]']
    for j,(sim,x,y,carga,_) in enumerate(pontos):
        if carga:
            sim += rf'\rlap{{\smash{{\raisebox{{1ex}}{{$\scriptstyle {abs(carga) if abs(carga) > 1 else ""}{"+" if carga > 0 else "-"}$}}}}}}'
        linhas.append(rf'\node[inner sep=1pt,font=\small] (at{j}) at ({x:.4f},{y:.4f}) {{{sim}}};')
    for a,b,n in ligacoes:
        if n not in (1,2,3):
            raise ValueError("Não foi possível determinar a ordem das ligações.")
        for j,k in ((a,b),(b,a)):
            ordem[j] += n
            vizinhos[j].append(atan2(pontos[k][2]-pontos[j][2],pontos[k][1]-pontos[j][1]))
        for deslocamento in range(1-n,n,2):
            ang = vizinhos[a][-1]
            dx,dy = -.037*deslocamento*sin(ang),.037*deslocamento*cos(ang)
            def extremidade(j, sinal):
                _,x,y,*_ = pontos[j]
                r = .24 if len(pontos[j][0]) > 1 else .18
                return f'({x+dx+sinal*r*cos(ang):.4f},{y+dy+sinal*r*sin(ang):.4f})'
            linhas.append(rf'\draw {extremidade(a,1)} -- {extremidade(b,-1)};')
    return linhas, ordem, vizinhos


def em_grade(pontos, ligacoes):
    """Posições com ângulos retos, a cadeia maior na horizontal. None para anéis, mais de 4 vizinhos ou falta de espaço."""
    viz = [{} for _ in pontos]
    for a,b,n in ligacoes:
        viz[a][b] = viz[b][a] = n
    if len(ligacoes) >= len(pontos) or max(map(len, viz)) > 4:
        return None
    hid = [p[0] == 'H' and len(v) == 1 and pontos[next(iter(v))][0] != 'H' for p,v in zip(pontos, viz)]

    def maior(a, pai=None):
        """Caminho mais longo; no empate, o de ligações simples: em ácidos o OH segue na cadeia e o =O vira ramo."""
        opcoes = [maior(b, a) for b in viz[a] if b != pai and not hid[b]]
        n, ordem, caminho = max(((n+1, o-viz[a][c[0]], c) for n,o,c in opcoes), default=(1,0,[]))
        return n, ordem, [a, *caminho]

    raiz = max((a for a in range(len(pontos)) if not hid[a]), key=lambda a: (maior(a)[:2], pontos[a][0] == 'C'))
    # Cada átomo entra logo depois do pai: filhos pesados primeiro, hidrogênios em seguida.
    fila, ordem = [(raiz, None)], []
    for a,pai in fila:
        pesados = sorted((b for b in viz[a] if b != pai and not hid[b]), key=lambda b: (maior(b, a)[0], maior(b, a)[1]-viz[a][b]), reverse=True)
        fila += [(b, a) for b in pesados]
        ordem += [(b, a) for b in pesados] + [(b, a) for b in viz[a] if b != pai and hid[b]]
    lugar, rumo, ocupado, passos = {raiz:(0,0)}, {raiz:(1,0)}, {(0,0)}, 0

    def por(k):
        nonlocal passos
        if k == len(ordem):
            return True
        passos += 1
        if passos > 20000:
            return False
        b,pai = ordem[k]
        (x,y),(dx,dy) = lugar[pai], rumo[pai]
        lados = [(dx,dy),(-dy,dx),(dy,-dx),(-dx,-dy)]
        if hid[b] and pai == raiz:                          # H-C na ponta esquerda, mas CH2 com um H de cada lado
            lados = [(-1,0),(0,1),(0,-1),(1,0)] if sum(hid[v] for v in viz[pai]) != 2 else [(0,1),(0,-1),(-1,0),(1,0)]
        elif hid[b] and sum(hid[v] for v in viz[pai]) == 2:
            lados = lados[1:3]+lados[:1]+lados[3:]
        for comprimento in (1,) if hid[b] else (1,2,3):
            for lx,ly in lados:
                casas = {(x+lx*i,y+ly*i) for i in range(1,comprimento+1)}
                if casas & ocupado:
                    continue
                ocupado.update(casas)
                lugar[b], rumo[b] = (x+lx*comprimento,y+ly*comprimento), (lx,ly)
                if por(k+1):
                    return True
                ocupado.difference_update(casas)
        return False
    return [lugar[a] for a in range(len(pontos))] if por(0) else None


def estrutura(smiles):
    """Fórmula estrutural plana, com todos os hidrogênios."""
    pontos, ligacoes = geometria(smiles, True)
    grade = em_grade(pontos, ligacoes)
    if grade:
        pontos = [[p[0], x*.85, y*.85, *p[3:]] for p,(x,y) in zip(pontos, grade)]
    return ''.join(tracar(pontos, ligacoes)[0])+r'\end{tikzpicture}'


def lewis(smiles):
    pontos, ligacoes = geometria(smiles, True)
    if any(sim not in VALENCIA or carga for sim,_,_,carga,_ in pontos):
        raise ValueError("Lewis disponível para moléculas simples sem cargas formais.")
    linhas, ordem, vizinhos = tracar(pontos, ligacoes)
    for j,(sim,x,y,_,_) in enumerate(pontos):
        livres = VALENCIA[sim]-ordem[j]
        if livres < 0 or livres%2 or not vizinhos[j]:
            raise ValueError("Não foi possível representar os pares de elétrons dessa espécie.")
        angulos = sorted(vizinhos[j])
        intervalos = list(zip(angulos, angulos[1:]+[angulos[0]+2*pi]))
        pares = [0]*len(intervalos)
        for _ in range(livres//2):
            pares[max(range(len(pares)), key=lambda k:(intervalos[k][1]-intervalos[k][0])/(1+pares[k]))] += 1
        for (a,b),q in zip(intervalos,pares):
            for k in range(1,q+1):
                ang = a+(b-a)*k/(q+1)
                r = .25 if len(sim)>1 else .2
                for d in (-.042,.042):
                    linhas.append(rf'\fill ({x+r*cos(ang)-d*sin(ang):.4f},{y+r*sin(ang)+d*cos(ang):.4f}) circle (.8pt);')
    return ''.join(linhas)+r'\end{tikzpicture}'

