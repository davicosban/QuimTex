"""Cache de estruturas por nome, compartilhado entre projetos e sessões."""
import hashlib
import json
import sqlite3
from contextlib import closing
from importlib.metadata import version
from pathlib import Path
from tempfile import NamedTemporaryFile


def gravar(destino, conteudo):
    if destino.exists() and destino.read_text("utf-8", "replace") == conteudo:
        return
    with NamedTemporaryFile("w", dir=destino.parent, delete=False, encoding="utf-8") as f:
        tmp = Path(f.name)
        f.write(conteudo)
    try:
        tmp.replace(destino)
    finally:
        tmp.unlink(missing_ok=True)


class Cache:
    def __init__(self, caminho):
        self.caminho = caminho.with_suffix(".sqlite3")
        h = hashlib.sha256()
        pasta = Path(__file__).parent
        for nome in ("nome2tex.py", "nomes_pt.py", "propriedades.py", "compostos.json", "estruturas.json"):
            h.update((pasta / nome).read_bytes())
        for pacote in ("py2opsin", "mol2chemfigPy3", "epam-indigo"):
            h.update(version(pacote).encode())
        self.chave = h.hexdigest()
        self.dados = {}
        self._salvos = {}
        try:
            with closing(self.abrir()) as db, db:
                db.execute("""CREATE TABLE IF NOT EXISTS compostos(
                    versao TEXT, nome TEXT, dados TEXT, PRIMARY KEY(versao,nome))""")
        except sqlite3.Error:
            self.caminho = None

    def abrir(self):
        return sqlite3.connect(self.caminho, timeout=.25)

    def buscar(self, nomes):
        faltam = [n for n in nomes if n not in self.dados]
        if self.caminho and faltam:
            try:
                with closing(self.abrir()) as db:
                    for i in range(0, len(faltam), 400):
                        lote = faltam[i:i+400]
                        sql = "SELECT nome,dados FROM compostos WHERE versao=? AND nome IN (" + ",".join("?"*len(lote)) + ")"
                        for nome, valor in db.execute(sql, (self.chave, *lote)):
                            item = json.loads(valor)
                            if isinstance(item, dict) and isinstance(item.get("smiles"), str):
                                self.dados[nome] = item
                                self._salvos[nome] = valor
            except (ValueError, sqlite3.Error):
                pass
        return self.dados

    def salvar(self, nomes):
        if not self.caminho:
            return
        linhas = []
        for n in nomes:
            valor = json.dumps(self.dados[n], ensure_ascii=False)
            if valor != self._salvos.get(n):
                linhas.append((self.chave, n, valor))
        if not linhas:
            return
        try:
            with closing(self.abrir()) as db, db:
                db.executemany("INSERT OR REPLACE INTO compostos VALUES(?,?,?)", linhas)
                db.execute("DELETE FROM compostos WHERE rowid IN (SELECT rowid FROM compostos ORDER BY rowid DESC LIMIT -1 OFFSET 4000)")
            for _, n, valor in linhas:
                self._salvos[n] = valor
        except sqlite3.Error:
            pass  # A compilação continua com os dados em memória.
