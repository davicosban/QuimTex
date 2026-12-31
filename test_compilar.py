"""Passadas do LaTeX em documentos temporários, com o compilador local."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import compilador


class TestCompilar(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name).resolve()
        self.tex = self.pasta / "main.tex"

    def compilar(self, texto=None):
        if texto:
            self.tex.write_text(texto, "utf-8")
        self.chamadas = []

        def rodar(args, pasta):
            self.chamadas.append(args[0])
            r = subprocess.run([compilador.ferramenta(args[0]), *args[1:]], cwd=pasta, env=compilador.ambiente(),
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=90)
            return r.returncode, r.stdout.decode("utf-8", "replace")
        log, ok, _ = compilador.compilar(self.tex, self.tex.read_text("utf-8"), rodar, lambda: False)
        self.assertTrue(ok, log[-800:])
        self.assertNotIn("undefined", log)
        return log

    def test_bibliografia(self):
        bib = self.pasta / "r.bib"
        bib.write_text("@book{a,author={A},title={Um},year={2020}}\n@book{b,author={B},title={Dois},year={2021}}", "utf-8")
        doc = (r"\documentclass{article}\begin{document}\tableofcontents\section{S}\label{s}Ver \ref{s} e \cite{a}." "\n"
               r"\bibliographystyle{plain}" "\n" r"\bibliography{r}" "\n" r"\end{document}")
        self.compilar(doc)
        self.assertEqual(self.chamadas.count("bibtex"), 1)
        self.compilar(doc.replace("Ver", "Veja"))
        self.assertEqual(self.chamadas, ["pdflatex"])                       # edição comum: uma passada
        self.compilar(doc.replace(r"\cite{a}", r"\cite{a,b}"))              # citação nova
        self.assertIn("bibtex", self.chamadas)
        self.assertIn("Dois", (self.pasta / "main.bbl").read_text("utf-8"))
        bib.write_text(bib.read_text("utf-8").replace("Dois", "Outro"), "utf-8")      # .bib corrigido
        self.compilar()
        self.assertIn("Outro", (self.pasta / "main.bbl").read_text("utf-8"))

    def test_include(self):
        (self.pasta / "cap.tex").write_text(r"\section{C}\label{c}\begin{figure}x\caption{F}\end{figure}", "utf-8")
        self.compilar(r"\documentclass{article}\begin{document}\listoffigures\ref{c}\include{cap}\end{document}")
        self.assertIn("F}", (self.pasta / "main.lof").read_text("utf-8"))
