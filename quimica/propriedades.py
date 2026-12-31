"""Propriedades calculadas localmente e grupos funcionais por SMARTS."""
import re
from functools import cache

from .balanco import analisar, atomos
from .nomes_pt import FICHAS, sem_acento

NOMES = {simbolo: nome for nome, simbolo in (par.split("=") for par in """hidrogênio=H hélio=He lítio=Li berílio=Be boro=B carbono=C nitrogênio=N oxigênio=O flúor=F neônio=Ne sódio=Na
magnésio=Mg alumínio=Al silício=Si fósforo=P enxofre=S cloro=Cl argônio=Ar potássio=K cálcio=Ca escândio=Sc titânio=Ti
vanádio=V cromo=Cr manganês=Mn ferro=Fe cobalto=Co níquel=Ni cobre=Cu zinco=Zn galio=Ga germanio=Ge arsênio=As
selênio=Se bromo=Br criptônio=Kr rubídio=Rb estrôncio=Sr ítrio=Y zircônio=Zr nióbio=Nb molibdênio=Mo tecnécio=Tc
rutênio=Ru ródio=Rh paládio=Pd prata=Ag cádmio=Cd índio=In estanho=Sn antimonio=Sb telúrio=Te iodo=I xenônio=Xe
césio=Cs bário=Ba lantânio=La cério=Ce praseodímio=Pr neodímio=Nd promécio=Pm samário=Sm európio=Eu gadolínio=Gd
térbio=Tb disprósio=Dy hólmio=Ho érbio=Er túlio=Tm itérbio=Yb lutécio=Lu háfnio=Hf tântalo=Ta tungstênio=W rênio=Re
ósmio=Os irídio=Ir platina=Pt ouro=Au mercúrio=Hg tálio=Tl chumbo=Pb bismuto=Bi polônio=Po astato=At radônio=Rn
frâncio=Fr rádio=Ra actínio=Ac tório=Th protactínio=Pa urânio=U neptunio=Np plutônio=Pu amerício=Am cúrio=Cm
berquélio=Bk califórnio=Cf einstênio=Es férmio=Fm mendelévio=Md nobélio=No laurêncio=Lr rutherfórdio=Rf dúbnio=Db
seabórgio=Sg bóhrio=Bh hássio=Hs meitnério=Mt darmstádtio=Ds roentgênio=Rg copernício=Cn nihônio=Nh fleróvio=Fl
moscóvio=Mc livermório=Lv tenesso=Ts oganessônio=Og""".split())}
ELEMENTOS = {sem_acento(nome): simbolo for simbolo, nome in NOMES.items()}

GRUPOS = {
    "ácido carboxílico": "[CX3](=O)[OX2H1]",
    "éster": "[CX3](=O)[OX2][#6]",
    "amida": "[NX3][CX3](=O)",
    "aldeído": "[CX3H1,H2](=O)",
    "cetona": "[#6][CX3](=O)[#6]",
    "fenol": "[c][OX2H1]",
    "álcool": "[CX4][OX2H1]",
    "éter": "[#6;!$(C=O)][OX2][#6;!$(C=O)]",
    "amina": "[NX3;!$(NC=O);!$(N=O)]",
    "nitrila": "[CX2]#N",
    "tiol": "[#6][SX2H1]",
    "haleto orgânico": "[#6][Cl,Br,F,I]",
}


def em_gramas(massa):
    return f"{round(massa, 4) + 1e-9:.2f}".replace(".", ",") + "~g/mol"      # 55,845 vira 55,85; o Indigo dá 18,0149996 para a água


@cache
def massa_atomica(simbolo):
    from indigo import Indigo
    return Indigo().loadMolecule(f"[{simbolo}]").molecularWeight()


# Siglas que também se leem como fórmula: NBS não é N+B+S e, em AcOH ou PrOH, Ac e Pr são acetila e propila.
SIGLA = re.compile(r"[A-Z]{3,}|PP|PS|.+(Ac|Pr).*|(Ac|Pr).+")
NAO_SIGLAS = set("KOH HCN KCN HOF COS OCS HNCO HOCN HSCN KSCN KOCN KNCO".split())


def especie(nome):
    """Fórmula e massa de um elemento ("ferro", "Fe") ou de uma fórmula com estado ou carga; None se for nome de composto."""
    formula = ELEMENTOS.get(sem_acento(nome), nome)
    if SIGLA.fullmatch(formula) and formula not in NAO_SIGLAS:
        return None
    try:
        contagem, _, formula = analisar(formula)
        if not contagem:
            return None
    except ValueError:
        return None
    return {"formula": rf"\ce{{{formula}}}", "massa": em_gramas(sum(n * massa_atomica(e) for e, n in contagem.items()))}


def percentual(formula):
    contagem = atomos(formula)
    massas = {e:n*massa_atomica(e) for e,n in contagem.items()}
    total = sum(massas.values())
    if total<=0:
        raise ValueError("Não há massa atômica disponível para a espécie.")
    return r";\ ".join(f"{e} {100*v/total:.2f}".replace(".", ",")+r"\%" for e,v in massas.items())


def propriedades(smiles):
    from indigo import Indigo
    indigo = Indigo()
    mol = indigo.loadMolecule(smiles)
    formula = mol.grossFormula().replace(" ", "")
    mol.aromatize()
    busca = indigo.substructureMatcher(mol)
    grupos = [nome for nome, padrao in GRUPOS.items() if busca.match(indigo.loadSmarts(padrao))]
    if not grupos and all(a.symbol() in ("C", "H") for a in mol.iterateAtoms()):
        grupos.append("hidrocarboneto")
    return {"formula": rf"\ce{{{formula}}}", "massa": em_gramas(mol.molecularWeight()), "funcao": ", ".join(grupos)}


def ficha(comando, nome):
    dados = FICHAS.get(sem_acento(nome))
    if not dados:
        raise ValueError(f"Sem { 'nome IUPAC' if comando == 'iupac' else 'fórmula condensada' } no catálogo para “{nome}”.")
    if comando == "iupac":
        return dados[0]
    return r"\ce{" + dados[1].replace("#", r"\bond{3}") + "}"
