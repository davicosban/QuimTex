"""Verifica histórico, cache de química, capítulos e balanceamento sem abrir janela."""
import random
import sqlite3
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import historico
from quimica.balanco import balancear
from quimica.cache import Cache
from quimica.fontes import fontes


class TestOtimizar(TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name).resolve()

    def test_historico(self):
        p = self.raiz
        (p/"20240101-010000.txt").write_bytes(b"antigo\r\n")
        textos = ["antigo\r\n"]
        rng = random.Random(721)
        texto = "".join(rng.choices("abcdeáç \n", k=7000))
        for i in range(29):
            texto = texto[:i*31] + f"exemplo {i}\r\n" + texto[i*31:]
            historico.guardar(p, texto, True)
            textos.append(texto)
        self.assertEqual([historico.ler(p,n) for n in reversed(historico.listar(p))], textos)
        self.assertLess(sum(f.stat().st_size for f in p.glob("*.fh")),30000)

    def test_cache_simultaneo(self):
        caminho = self.raiz/"cache.json"
        a,b = Cache(caminho), Cache(caminho)
        for c, nome, smiles in ((a,"etano","CC"),(b,"teste","")):
            c.dados[nome] = {"smiles":smiles}
            c.salvar([nome])
        outro = Cache(caminho)
        self.assertEqual(list(outro.buscar(["etano"])),["etano"])
        self.assertEqual(outro.buscar(["teste"])["teste"]["smiles"],"")
        self.assertTrue(caminho.with_suffix(".sqlite3").exists())

    def test_inclusoes(self):
        indice = {}
        principal = self.raiz/"main.tex"
        principal.write_text(r"\includeonly{um}\include{um}\include{dois}\input{tres}", "utf8")
        for n in ("um","dois","tres"):
            (self.raiz/(n+".tex")).write_text("\\formula{"+n+"}", "utf8")
        _, usos, _ = fontes(principal,self.raiz,indice)
        self.assertEqual([u.nome for u in usos], ["um","tres"])
        with patch.object(Path,"read_text",side_effect=AssertionError("releu arquivo inalterado")):
            fontes(principal,self.raiz,indice)
        (self.raiz/"um.tex").write_text(r"\formula{etanol}", "utf8")
        self.assertEqual(fontes(principal,self.raiz,indice)[1][0].nome,"etanol")

    def test_fracoes(self):
        self.assertEqual(balancear("C2H6 + O2 -> CO2 + H2O"),"2 C2H6 + 7 O2 -> 4 CO2 + 6 H2O")
        self.assertEqual(balancear("Al + O2 -> Al2O3"),"4 Al + 3 O2 -> 2 Al2O3")
        self.assertEqual(balancear("H2O -> H2 + O2"),"2 H2O -> 2 H2 + O2")
        with self.assertRaises(ValueError):
            balancear("H2O + H2 -> O2")
