"""Confere a biblioteca: py teste_nomes.py"""
import warnings
import nome2tex
import os
from pathlib import Path
os.environ["PATH"] += os.pathsep + str(Path(nome2tex.java()).parent)
from indigo import Indigo
from py2opsin import py2opsin
from nomes_pt import NOMES, traduz

# (português, inglês esperado) para as regras
CASOS = """metano=methane|etanol=ethanol|propan-2-ol=propan-2-ol|but-2-eno=but-2-ene|etino=ethyne
propanona=propan-2-one|etanal=acetaldehyde|1,3-dimetilciclohexano=1,3-dimethylcyclohexane
1,3-dimetilcicloexano=1,3-dimethylcyclohexane|cicloexeno=cyclohexene|2-metilbutano=2-methylbutane
ácido etanoico=acetic acid|ácido propanoico=propanoic acid|ácido etanodioico=oxalic acid
etanoato de etila=ethyl acetate|butanoato de metila=methyl butanoate|benzoato de metila=methyl benzoate
cloreto de etila=chloroethane|brometo de isopropila=2-bromopropane|metoxietano=methoxyethane
etanamina=ethanamine|dimetilamina=dimethylamine|etanamida=acetamide|etanonitrila=acetonitrile
2-cloropropano=2-chloropropane|fenilamina=aniline|etano-1,2-diol=ethane-1,2-diol
buta-1,3-dieno=buta-1,3-diene|terc-butanol=tert-butanol|hidroxibenzeno=phenol|metanotiol=methanethiol"""
CASOS = [c.split("=") for c in CASOS.replace("\n", "|").split("|")]

warnings.simplefilter("ignore")
pt = [p for p, _ in CASOS] + list(NOMES)
esperado = [e for _, e in CASOS] + list(NOMES.values())
canonico = lambda s: s and Indigo().loadMolecule(s).canonicalSmiles()
achado = [canonico(s) for s in py2opsin([traduz(p) for p in pt])]
certo = [canonico(s) for s in py2opsin(esperado)]
assert len(achado) == len(certo) == len(pt)
erros = [(p, traduz(p)) for p, a, c in zip(pt, achado, certo) if not c or a != c]
print(f"{len(pt) - len(erros)}/{len(pt)} ok", erros)
assert not erros
