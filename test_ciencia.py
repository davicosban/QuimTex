"""Regressões do painel Ciência com documentos temporários."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import math

from ciencia import bib,conferir,indexar

class TestCiencia(TestCase):
    def test_sumario(self):
        with TemporaryDirectory() as d:
            base=Path(d).resolve()
            (base/'main.tex').touch()
            (base/'cap.tex').write_text(r'''\subsection{Dados}
\input{main}
\label{cap:dados}
\cite{a,b}''','utf8')
            texto=r'''% \section{ignorar}
\section*[Curto]{A \textbf{água}}\input{cap}
\begin{verbatim}\section{ignorar}\end{verbatim}
\section{Fim}
\end{document}\section{ignorar}'''
            r=indexar(base,base/'main.tex',['main.tex','cap.tex'],'main.tex',texto)
            self.assertEqual([(s['titulo'],s['linha']) for s in r['secoes']],[('A água',2),('Dados',1),('Fim',4)])
            self.assertEqual(r['rotulos'],['cap:dados'])
            self.assertEqual(r['citadas'],['a','b'])

    def test_bib(self):
        r=list(bib('% abc\n@article{a,\n title={Água e {H2O}},author="Autor",year=2026}\n@book(b, title="B")','a.bib'))
        self.assertEqual([(i['chave'],i['linha']) for i in r],[('a',2),('b',4)])
        self.assertEqual(r[0]['title'],'Água e {H2O}')
        self.assertEqual(r[0]['year'],'2026')

    def test_coeficientes(self):
        r=conferir('H2 + O2 -> H2O')[0]
        self.assertFalse(r['ok'])
        self.assertEqual(r['sugestao'],'2 H2 + O2 -> 2 H2O')
        self.assertTrue(conferir('2H2+O2->2H2O')[0]['ok'])
        self.assertTrue(conferir('CuSO4·5H2O -> CuSO4 + 5 H2O')[0]['ok'])

    def test_carga(self):
        self.assertTrue(conferir('Fe^3+ + e^- -> Fe^2+')[0]['ok'])
        self.assertFalse(conferir('Fe^3+ -> Fe^2+')[0]['ok'])
        self.assertTrue(conferir('Ag+(aq) + Cl-(aq) -> AgCl(s)')[0]['ok'])

    def test_por_nome(self):
        self.assertTrue(conferir('metano + 2 oxigênio -> dióxido de carbono + 2 água')[0]['ok'])
        r=conferir('hidrogênio + oxigênio <=>[Δ] água')[0]
        self.assertIn('<=>[Δ]',r['sugestao'])
        self.assertTrue(conferir(r['sugestao'])[0]['ok'])

    def test_etapas(self):
        self.assertEqual([e['ok'] for e in conferir('2 H2 + O2 -> 2 H2O -> H2 + O2')],[True,False])

    def test_invalidas(self):
        for s in ['H2 -> Xx2','H2 + -> H2','H2','0 H2 -> H2','e^- -> e^-','água -> desconhecido']:
            with self.subTest(s=s), self.assertRaises(ValueError):conferir(s)

    def test_modelos(self):
        dados=json.loads((Path(__file__).parent/'web/modelos.json').read_text('utf8'))
        self.assertGreaterEqual(len(dados['modelos']),160)
        for m in dados['modelos']:
            atomos=m['atomos']
            self.assertTrue(all(math.isfinite(x) for a in atomos for x in a[1:]))
            for i,j,ordem in m['ligacoes']:
                self.assertIn(ordem,(1,2,3))
                d=math.dist(atomos[i][1:],atomos[j][1:])
                self.assertTrue(.5<d<3,(m['nomes'],i,j,d))
            if 'metano' in m['nomes']:
                self.assertEqual(len(atomos),5)
                self.assertGreater(max(abs(a[3]) for a in atomos),.2)

