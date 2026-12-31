"""Testes do QuimTex sem interface: python -m unittest test_quimica."""
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import compilador
from quimica.balanco import ELEMENTOS as SIMBOLOS, balancear
from quimica.fontes import fontes
from quimica.gera import Gerador, gerado, alinhados
from quimica.eletrons import NUMERO, distribuir
from quimica.estrutural import em_grade, geometria
from quimica import mecanismo
from math import cos, radians, sin
from quimica.anel import anel, com_anel
from quimica.linear import bastao, digitada, linear, virado
from quimica.projecoes import EQUATORIAL, VOLTA, cadeira, fischer, newman
from quimica.nome2tex import ESTRUTURAS, Opsin, desenhar
from quimica.nomes_pt import EXIBIR
from quimica.propriedades import ELEMENTOS, especie, ficha, propriedades


class TestQuimica(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name).resolve()
        self.tex = self.raiz / "main.tex"
        self.cache = self.raiz / "cache.json"
        self.saida = self.raiz / "quimica.tex"

    def test_capitulos(self):
        self.tex.write_text(r"""\input{quimica}
\input{parte} % \quimica{falso}
\verb|\quimica{falso}|
\begin{verbatim}\massa{falso}\end{verbatim}
\include{parte}
\end{document}\quimica{falso}""", "utf-8")
        parte = self.raiz / "parte.tex"
        parte.write_text("\\input{main}\n\\quimica [3cm]{benzeno}\n\\formula {água}", "utf-8")
        (self.raiz/"rascunho.tex").write_text(r"\quimica{falso}", "utf-8")
        _, usos, inclui = fontes(self.tex, self.raiz)
        self.assertTrue(inclui)
        self.assertEqual([(u.arquivo, u.linha, u.nome) for u in usos],
                         [(parte, 2, "benzeno"), (parte, 3, "água")])

    def test_cache(self):
        with patch.object(Opsin, "resolver", return_value={"benzneo":"", "etano":"CC"}) as resolver:
            for prefixo in ("", "\n", "Texto\n\n"):
                self.tex.write_text(prefixo + r"\formula{etano}\quimica{benzneo}", "utf-8")
                gerador = Gerador(self.cache)
                erros = gerador.preparar(self.tex, *fontes(self.tex, self.raiz)[1:])
                self.assertEqual(erros[0][0].linha, prefixo.count("\n")+1)
                self.assertIn("benzeno", erros[0][1])
                if not prefixo:
                    tempo = self.saida.stat().st_mtime_ns
                self.assertEqual(tempo, self.saida.stat().st_mtime_ns)
            resolver.assert_called_once()
            self.assertIn("C2H6", self.saida.read_text("utf-8"))

    def test_arquivo_gerado_pela_versao_anterior(self):
        self.tex.write_text(r"\input{quimica}\condensada{hexanal}", "utf-8")
        self.saida.write_text("% Gerado pelo Folha. Edite os comandos no arquivo de origem.\n", "utf-8")
        self.assertFalse(Gerador(self.cache).preparar(self.tex, *fontes(self.tex, self.raiz)[1:]))
        self.assertTrue(self.saida.read_text("utf-8").startswith("% Gerado pelo QuimTex."))

    def test_proteger_manual(self):
        self.tex.write_text(r"\input{quimica}\quimica{teste}", "utf-8")
        self.saida.write_text("Conteúdo meu", "utf-8")
        with self.assertRaises(ValueError):
            Gerador(self.cache).preparar(self.tex, *fontes(self.tex, self.raiz)[1:])
        self.assertEqual(self.saida.read_text("utf-8"), "Conteúdo meu")

    def test_elementos_e_formulas(self):
        for nome, formula, massa in (("Ferro","Fe","55,85"), ("Fe","Fe","55,85"), ("hidrogênio","H","1,01"), ("H2O","H2O","18,02"),
                                     ("Ca(OH)2","Ca(OH)2","74,09"), ("NaCl","NaCl","58,44"), ("CO","CO","28,01"), ("KOH","KOH","56,11"), ("actínio","Ac","227,03")):
            self.assertEqual(especie(nome), {"formula": rf"\ce{{{formula}}}", "massa": massa + "~g/mol"})
        for nome in ("etanol", "água", "TNT", "Benzeno", "", "Ferr", "NBS", "NCS", "PCC", "PVC", "AcOH", "Ac2O", "NaOAc", "PrOH"):
            self.assertIsNone(especie(nome))
        self.assertEqual(len(ELEMENTOS), 118)
        self.assertLessEqual(set(ELEMENTOS.values()), SIMBOLOS)
        self.tex.write_text(r"\input{quimica}\massa{Ferro}\formula{ H2O }\massa{etanol}\massa{Xy}", "utf-8")
        erros = Gerador(self.cache).preparar(self.tex, *fontes(self.tex, self.raiz)[1:])
        self.assertEqual([u.nome for u, _ in erros], ["Xy"])
        texto = self.saida.read_text("utf-8")
        for esperado in ("55,85~g/mol", r"\ce{H2O}", "46,07~g/mol"):
            self.assertIn(esperado, texto)
        self.assertTrue(gerado(self.saida))

    def test_balancear(self):
        self.assertEqual(balancear("H2+O2 -> H2O"), "2 H2 + O2 -> 2 H2O")
        self.assertEqual(balancear("Ca(OH)2 + HCl -> CaCl2 + H2O"), "Ca(OH)2 + 2 HCl -> CaCl2 + 2 H2O")
        for erro in ("C+O2->CO+CO2","Foo->Foo","Na+ + Cl- -> NaCl+","H2 -> O2","H2 + -> H2"):
            with self.assertRaises(ValueError):
                balancear(erro)

    def test_reacao(self):
        self.tex.write_text(r"""\input{quimica}\reacao[8cm]{2 etanol + cloro <=>[H2SO4, 140 °C][Δ] (R)-butan-2-ol + H2O -> eteno}
\reacao{etanol}
\reacao{etanol + -> eteno}
\reacao{benzneo -> eteno}""", "utf-8")
        gerador = Gerador(self.cache)
        self.addCleanup(gerador.motor.fechar)
        erros = gerador.preparar(self.tex, *fontes(self.tex, self.raiz)[1:])
        self.assertEqual([u.linha for u, _ in erros], [2, 3, 4])
        for (_, msg), esperado in zip(erros, ("Falta a seta", "Falta um composto", "benzeno")):
            self.assertIn(esperado, msg)
        texto = self.saida.read_text("utf-8")
        for esperado in (r"2\,\folhaitem{\chemfig", r"\ce{Cl2}", r"\ce{H2SO4}, 140 \textdegree{}C", r"$\Delta$", r"\ce{<=>[", r"\ce{->[", r"\parbox{\folhalargura}"):
            self.assertIn(esperado, texto)

    def test_estrutura(self):
        def desenho(texto):
            return linear(texto).removeprefix(r"\chemfig[atom sep=2.5em]")
        self.assertEqual(desenho("H-C=-C-H"), "{H-C~C-H}")
        self.assertEqual(desenho("H - C≡C - H"), "{H-C~C-H}")
        self.assertEqual(desenho("O=C=O"), "{O=C=O}")
        self.assertEqual(desenho("CH3-NH3^+"), "{CH_{3}-NH_{3}^{+}}")
        self.assertEqual(desenho("H-C(-H)(-OH)-H"), "{H-C(-[2,,1,1]H)(-[6,,1,1]OH)-H}")
        self.assertEqual(desenho("H3C(-H)-Cl"), "{H_{3}C(-[2,,2,1]H)-Cl}")
        for errado in ("", "H-", "-H", "H-Cz", "H--H", "C(-H", "C()", "C(H)", "C(-C(-H))", "H-C(-H)(-H)(-H)-H", "h-c"):
            with self.assertRaises(ValueError, msg=errado):
                linear(errado)

    def test_estrutura_pelo_nome(self):
        for smiles, largura, altura in (("C#C", 3, 0), ("CC", 3, 2), ("CC(=O)O", 4, 2), ("CC(C)(C)C", None, None), ("CC(C)CC(N)C(=O)O", None, None)):
            pontos, ligacoes = geometria(smiles, True)
            grade = em_grade(pontos, ligacoes)
            self.assertEqual(len(set(grade)), len(pontos), smiles)              # nenhum átomo em cima de outro
            for a, b, _ in ligacoes:
                self.assertTrue((grade[a][0] == grade[b][0]) != (grade[a][1] == grade[b][1]), smiles)
            if largura is not None:
                self.assertEqual([max(c)-min(c) for c in zip(*grade)], [largura, altura], smiles)
        self.assertIsNone(em_grade(*geometria("c1ccccc1", True)))
        self.tex.write_text(r"\input{quimica}\estrutura{etino}\estrutura{H-C=-C-H}\estrutura{CH4}\estrutura{nadadisso}", "utf-8")
        _, usos, inclui = fontes(self.tex, self.raiz)
        falhas = Gerador(self.cache).preparar(self.tex, usos, inclui)
        self.assertEqual([u.nome for u, _ in falhas], ["nadadisso"])

    def test_distribuicao(self):
        def escrita(texto):
            return " ".join(f"{s}{q}" for s, q in distribuir(texto))
        ar = "1s2 2s2 2p6 3s2 3p6"
        for texto, esperado in (("H", "1s1"), ("hidrogênio", "1s1"), ("Ferro", ar + " 4s2 3d6"), ("Fe^2+", ar + " 3d6"), ("Fe3+", ar + " 3d5"),
                                ("Cr", ar + " 4s1 3d5"), ("cobre", ar + " 4s1 3d10"), ("Cu^+", ar + " 3d10"), ("Cl^-", ar), ("Na+", "1s2 2s2 2p6"),
                                ("O^2-", "1s2 2s2 2p6"), ("H^-", "1s2"), ("Br", ar + " 4s2 3d10 4p5")):
            self.assertEqual(escrita(texto), esperado, texto)
        self.assertTrue(escrita("Pb^2+").endswith("6s2 4f14 5d10"))
        self.assertTrue(escrita("Eu^3+").endswith("5p6 4f6"))
        self.assertEqual((NUMERO["Og"], NUMERO["Fe"], len(NUMERO)), (118, 26, 118))
        for simbolo, z in NUMERO.items():
            self.assertEqual(sum(q for _, q in distribuir(simbolo)), z, simbolo)
            for carga in range(1, min(z, 8)):
                self.assertEqual(sum(q for _, q in distribuir(f"{simbolo}^{carga}+")), z - carga, simbolo)
        for errado in ("Xx", "água", "H^+", "+", "Cl^9-", "NaCl"):
            with self.assertRaises(ValueError, msg=errado):
                distribuir(errado)

    def test_alinha_pelo_meio(self):
        self.tex.write_text(r"\input{quimica}\quimica{benzeno}", "utf-8")
        Gerador(self.cache).preparar(self.tex, *fontes(self.tex, self.raiz)[1:])
        self.assertIn(r"\ensuremath{\vcenter{\hbox{\usebox{\folhacaixa}}}}", self.saida.read_text("utf-8"))

    def test_vizinhos_separados(self):
        self.tex.write_text(r"\documentclass{article}\usepackage{chemfig}\input{quimica}\newcommand\mede[1]{\sbox0{#1}\typeout{MEDE \the\wd0}}\begin{document}"
                            r"\mede{\quimica{R-C-R}}\mede{\quimica{R-C-R} \quimica{R-C-R}}\mede{\quimica{R-C-R}\quad\quimica{R-C-R}}\mede{a \quimica{R-C-R}}\mede{a }"
                            r"\end{document}", "utf-8")
        gerador = Gerador(self.cache)
        self.addCleanup(gerador.motor.fechar)
        self.assertEqual(gerador.preparar(self.tex, *fontes(self.tex, self.raiz)[1:]), [])
        subprocess.run([compilador.ferramenta("pdflatex"), "-interaction=nonstopmode", "main.tex"], cwd=self.raiz, capture_output=True, stdin=subprocess.DEVNULL, env=compilador.ambiente(), timeout=90)
        um, dois, quad, texto, letra = (float(x) for x in re.findall(r"MEDE ([\d.]+)pt", (self.raiz / "main.log").read_text("utf-8", "replace")))
        self.assertAlmostEqual(dois, 2 * um + 13.33, 1)      # o espaço comum e mais 1em
        self.assertAlmostEqual(quad, 2 * um + 10, 1)         # quem já pôs \quad fica como estava
        self.assertAlmostEqual(texto, letra + um, 1)         # no meio do texto, nada muda

    def test_mecanismo(self):
        nome = lambda n: "<" + n + ">"
        sn2 = mecanismo.montar("HO^-@1 + H3C!1-@2Br!2 -> HO-CH3 + Br^-", nome)
        self.assertIn(r"\chemfig[atom sep=2.5em]{H|@{q1a0}\charge{90=\:}{O}^{-}}", sn2)
        self.assertIn(r"{H_{3}|@{q2a0}C-[@{q2b1}]@{q2a1}Br}", sn2)
        for seta in ("(q1a0.90)to[out=90,in=90,min distance=14pt](q2a0.90)", "(q2b1.90)to[out=90,in=90,min distance=14pt](q2a1.90)"):
            self.assertIn(seta, sn2)
        carbonila = mecanismo.montar("HO^-@1 + R-C!1(=@2O!2)-H", nome)          # sem a seta da reação também vale
        self.assertIn("(q1a0.270)to[out=270,in=270", carbonila)                  # em cima do C já há o O
        self.assertIn("(q2b2.0)to[out=0,in=0", carbonila)
        cheio = "H-C!1(-H)(-H)-Br"
        self.assertIn("out=90,in=135", mecanismo.montar("HO^-@1 + " + cheio, nome))
        self.assertIn("out=90,in=45", mecanismo.montar(cheio + " + HO^-@1", nome))
        self.assertEqual(mecanismo.compostos("etanol + H!1-@1Cl -> H2O + cloroetano + Br^-"), {"etanol", "cloroetano"})
        for errado in ("HO^-@1 + CH3-Br", "HO^- + CH3-Br", "HO^-@1 + C!1-@1Br", "@1HO^- + C!1-Br", "HO^-@1!1 + C-Br", "HO^-@1 + C!1-Zz"):
            with self.assertRaises(ValueError, msg=errado):
                mecanismo.montar(errado, nome)
        self.tex.write_text(r"\input{quimica}\mecanismo{HO^-@1 + H3C!1-@2Br!2 -> metanol + Br^-}", "utf-8")
        self.assertEqual(Gerador(self.cache).preparar(self.tex, *fontes(self.tex, self.raiz)[1:]), [])
        self.assertNotIn("#", self.saida.read_text("utf-8").split(r"\csname folha@mecanismo@")[-1])

    def test_bastao(self):
        for texto, esperado in (("R-C-R", "R-[:30,,1]-[:-30,,,1]R"), ("R-C(-R)-R", "R-[:30,,1](-[:90,,,1]R)-[:-30,,,1]R"),
                                ("R1-C(-R')(-R)-R2", "R_{1}-[:30,,1](-[:120,,,1]R')(-[:60,,,1]R)-[:-30,,,1]R_{2}"),
                                ("R-C(=O)-O-H", "R-[:30,,1](=[:90,,,1]O)-[:-30,,,1]O-[:30,,1,1]H"), ("R-CH2-CH3", "R-[:30,,1]-[:-30]"),
                                ("R-C=-C-R", "R-[:0,,1]~[:0]-[:0,,,1]R"), ("C-C(-R)-C", "-[:30](-[:90,,,1]R)-[:-30]"),
                                ("HO-C-C", "HO-[:30,,2]-[:-30]")):
            self.assertEqual(bastao(texto), rf"\chemfig{{{esperado}}}", texto)
        self.assertIn(r"\bullet", bastao("R-C*-R"))
        for errado in ("R-C(-R)(-R)(-R)-R", "R-C(=O)(-R)-R", "C=C=-C", "R-Zz-R", "R-C(-R"):
            with self.assertRaises(ValueError, msg=errado):
                bastao(errado)
        for texto, sim in (("R-C-R", True), ("H-C=-C-H", True), ("TNT", False), ("H2O", False), ("butan-1-ol", False), ("2,4-D", False), ("N-metilanilina", False)):
            self.assertEqual(digitada(texto), sim, texto)
        self.tex.write_text(r"\input{quimica}\quimica{R-C*-R}", "utf-8")
        self.assertEqual(Gerador(self.cache).preparar(self.tex, *fontes(self.tex, self.raiz)[1:]), [])
        self.assertNotIn("#", bastao("R-C*-R"))           # o chemfig não lê # vindo de macro

    def test_anel(self):
        self.assertEqual(anel("ciclopropano(1-R)"), r"\chemfig{-[:180]-[:60](-[:90,,,1]R)-[:300]}")
        self.assertEqual(anel("ciclo-hexano(-R)"), anel("cicloexano(1-R)"))
        self.assertIn("(-[:150,,,4]HOOC)", anel("benzeno(6-COOH)"))
        self.assertIn(r"\chemabove{N}{H}", anel("pirrol(2-R)"))
        for nome, sim in (("benzeno(1-R)(4-OH)", True), ("benzeno", False), ("bis(2-etilhexil)amina", False), ("(R)-butan-2-ol", False)):
            self.assertEqual(com_anel(nome), sim, nome)
        for errado in ("benzeno(7-R)", "benzeno(1=O)", "benzeno(1-R)(1-R)", "naftaleno(1-R)", "benzeno(1-Zz)", "piridina(1-R)", "ciclo-hexano(1-R)(1-R)(1-R)"):
            with self.assertRaises(ValueError, msg=errado):
                anel(errado)
        with self.assertRaisesRegex(ValueError, "quis dizer “benzeno”"):
            anel("benzenno(1-R)")
        for texto, angulo, esperado in (("NO2", 180, ("O_{2}N", 2)), ("O2N", 180, ("O_{2}N", 2)), ("HO", 0, ("OH", 1)), ("OH", 180, ("HO", 2)), ("CH3", 90, ("CH_{3}", 1)),
                                         ("NH3^+", 180, ("H_{3}N^{+}", 2)), ("NH3^+", 0, ("NH_{3}^{+}", 1)), ("COO^-", 180, ("O^{-}OC", 3)), ("COO^-", 0, ("COO^{-}", 1)),
                                         ("H3CO", 180, ("H_{3}CO", 3)), ("H3CO", 0, ("OCH_{3}", 1)), ("HOH2C", 180, ("HOH_{2}C", 4)), ("HOCH2", 180, ("HOH_{2}C", 4)),
                                         ("HOCH2", 0, ("CH_{2}OH", 1)), ("NC", 180, ("NC", 2)), ("CN", 180, ("NC", 2)), ("SO3H", 180, ("HO_{3}S", 3)), ("HOOC", 90, ("HOOC", 4)),
                                         ("H", 180, ("H", 1)), ("R1", 180, ("R_{1}", 1)), ("CHO", 180, ("OHC", 3)), ("OHC", 0, ("CHO", 1))):
            self.assertEqual(virado(texto, angulo), esperado, texto)
        self.tex.write_text(r"\input{quimica}\quimica{benzeno(1-R)}\reacao{benzeno(1-R) + Br2 -> benzeno(1-R)(4-Br) + HBr}\massa{benzeno(1-R)}", "utf-8")
        falhas = Gerador(self.cache).preparar(self.tex, *fontes(self.tex, self.raiz)[1:])
        self.assertEqual([u.comando for u, _ in falhas], ["massa"])

    def test_texto_embaixo(self):
        self.tex.write_text(r"""\input{quimica}\begin{document}
\quimica{benzeno}[Anel \ce{C6H6}] e \quimica[3cm]{etanol}[Álcool]
\quimica{propano}

\quimica{butano}[Só]
\begin{tabular}{cc}\quimica{metano}[A] & \estrutura{etino}[B] \\ \quimica{hexano}[C]\end{tabular}
\end{document}""", "utf-8")
        usos = fontes(self.tex, self.raiz)[1]
        self.assertEqual([(u.nome, u.texto, u.largura) for u in usos][:3], [("benzeno", r"Anel \ce{C6H6}", ""), ("etanol", "Álcool", "3cm"), ("propano", "", "")])
        self.assertEqual(Gerador(self.cache).preparar(self.tex, usos, True), [])
        grupos = [l for l in self.saida.read_text("utf-8").splitlines() if "folha@grupo@" in l and l.startswith(r"\expandafter\def")]
        self.assertEqual([l.count(r"\folhamede") for l in grupos], [2, 2, 2, 2])
        self.assertIn(r"\folhamede{\linewidth}{quimica}{benzeno}\folhamede{3cm}{quimica}{etanol}", grupos[0])
        self.tex.write_text("\\begin{document}\n\\quimica{etanol}[E] \\quimica{benzeno}[B]\n\n\\quimica{etanol}[E]\n\\end{document}", "utf-8")
        linhas = alinhados(fontes(self.tex, self.raiz)[1])
        self.assertTrue(any("etanol@E@2}" in l and "benzeno" in l for l in linhas))
        self.assertTrue(any(l.endswith(r"etanol@E@4}\endcsname{}") for l in linhas))          # sozinho: sem a folga do outro lugar

    def test_projecoes(self):
        x = y = 0
        for _, a in VOLTA:                                       # o anel da cadeira fecha
            x, y = x + cos(radians(a)), y + sin(radians(a))
        self.assertAlmostEqual(abs(x) + abs(y), 0)
        lados = [a for _, a in VOLTA]
        for i, (p, _) in enumerate(VOLTA):                       # equatorial: paralelo às ligações vizinhas das do vértice, para fora
            self.assertEqual({(EQUATORIAL[p] - lados[(i + 1) % 6]) % 180, (EQUATORIAL[p] - lados[(i - 2) % 6]) % 180}, {0}, p)
        self.assertIn("(-[:10,.7,,1]OH)", cadeira("1-OH eq 4-CH3 ax"))
        self.assertIn("(-[:90,.9,,1]CH_{3})", cadeira("1-OH equatorial, 4-CH3 axial"))
        self.assertEqual(fischer("CHO, OH-H, CH2OH"), r"\chemfig{CHO-[6,,1](-[4,,,2]HO)(-[0,,,1]H)-[6,,,1]CH_{2}OH}")
        self.assertEqual(newman("CH3 H H / CH3 H H"), newman("CH3, H, H / CH3, H, H / 180"))
        self.assertNotEqual(newman("CH3 H H / CH3 H H / gauche"), newman("CH3 H H / CH3 H H / eclipsada"))
        for f, errado in ((newman, "H H / H H H"), (newman, "H H H / H H H / torto"), (newman, "H H H"), (fischer, "CHO, CH2OH"), (fischer, "CHO, OH, CH3"),
                          (cadeira, "7-OH eq"), (cadeira, "1-OH"), (cadeira, "1-OH eq 1-R eq"), (cadeira, "1-Zz ax")):
            with self.assertRaises(ValueError, msg=errado):
                f(errado)

    def test_propriedades(self):
        self.assertEqual(propriedades("C1=CC=CC=C1")["massa"], "78,11~g/mol")
        self.assertEqual(propriedades("CC(=O)C")["funcao"], "cetona")
        self.assertEqual(propriedades("C1=CC=CC=C1O")["funcao"], "fenol")
        self.assertEqual(ficha("iupac", "acetona"), "propan-2-ona")
        self.assertEqual(ficha("condensada", "etanol"), r"\ce{CH3CH2OH}")
        with self.assertRaises(ValueError):
            ficha("iupac", "desconhecido")

    def test_catalogo_sem_java(self):
        motor = Opsin()
        self.addCleanup(motor.fechar)
        with patch.object(motor, "iniciar", side_effect=AssertionError("Iniciou Java")):
            dados = motor.resolver(EXIBIR.values())
            self.assertEqual(len(dados), len(EXIBIR))
            self.assertTrue(all(dados.values()))
        self.assertEqual(motor._consultar(list(ESTRUTURAS)), ESTRUTURAS)

    def test_ociosidade(self):
        motor = Opsin(ociosidade=0.3)
        self.addCleanup(motor.fechar)
        nome = "2,2-dimetilhex-3-ino"
        a = motor.resolver([nome, "benzeno"])
        self.assertTrue(all(a.values()))
        processo = motor.proc
        processo.wait(timeout=5)
        self.assertIsNone(motor.proc)
        self.assertEqual(motor.resolver([nome, "benzeno"]), a)
        self.assertNotEqual(motor.proc.pid, processo.pid)

    def test_java(self):
        motor = Opsin()
        self.addCleanup(motor.fechar)
        a = motor.resolver(["(R)-butan-2-ol", "(S)-butan-2-ol", "benzneo"])
        pid = motor.proc.pid
        b = motor.resolver(["(E)-but-2-eno", "(Z)-but-2-eno"])
        self.assertEqual(motor.proc.pid, pid)
        self.assertEqual(a.pop("benzneo"), "")
        for dados in (a,b):
            self.assertEqual(len(set(map(desenhar, dados.values()))), 2)
        invalidos = [k for k,v in motor.resolver(EXIBIR.values()).items() if not v]
        self.assertEqual(invalidos, [])
