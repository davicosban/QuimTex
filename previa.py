"""Entrega o PDF por intervalos HTTP no mesmo servidor local da interface."""
import secrets
import shutil
import tempfile
import threading
from pathlib import Path

import bottle


class Previa:
    def __init__(self):
        self._trava = threading.Lock()
        self._pasta = None
        self._ultima = None
        self._nomes = []
        self._exibido = None

    def limpar(self):
        with self._trava:
            self._ultima = None
            self._nomes.clear()
            self._exibido = None
            if self._pasta:
                self._pasta.cleanup()
                self._pasta = None

    def publicar(self, pdf, raiz):
        if pdf.is_symlink() or not pdf.resolve().is_relative_to(raiz):
            raise ValueError("O PDF deve estar dentro do projeto.")
        with self._trava:
            info = pdf.stat()
            chave = pdf, info.st_mtime_ns, info.st_size
            if chave != self._ultima:
                if not self._pasta:
                    self._pasta = tempfile.TemporaryDirectory(prefix="folha-pdf-", ignore_cleanup_errors=True)
                pasta = Path(self._pasta.name)
                nome = secrets.token_urlsafe(24) + ".pdf"
                # O compilador pode reescrever o PDF enquanto o visor ainda lê a versão anterior.
                shutil.copyfile(pdf, pasta / nome)
                self._ultima = chave
                self._nomes.append(nome)
                while len(self._nomes) > 3:
                    antigo = next(n for n in self._nomes if n != self._exibido)
                    self._nomes.remove(antigo)
                    try:
                        (pasta / antigo).unlink(missing_ok=True)
                    except PermissionError:
                        pass  # o Windows libera o arquivo ao terminar o envio
            return "/previa/" + self._nomes[-1]

    def confirmar(self, url):
        with self._trava:
            nome = url.removeprefix("/previa/") if url else None
            if nome in self._nomes:
                self._exibido = nome

    def exportar(self, url, destino):
        with self._trava:
            nome = url.removeprefix("/previa/") if url else self._exibido
            if nome not in self._nomes:
                raise ValueError("Prévia indisponível. Recompile o documento.")
            with tempfile.NamedTemporaryFile(dir=destino.parent, delete=False) as f:
                tmp = Path(f.name)
            try:
                shutil.copyfile(Path(self._pasta.name)/nome, tmp)
                tmp.replace(destino)
            finally:
                tmp.unlink(missing_ok=True)

    def servir(self, nome):
        with self._trava:
            if nome not in self._nomes:
                bottle.abort(404)
            resposta = bottle.static_file(nome, root=self._pasta.name, mimetype="application/pdf")
            resposta.set_header("Cache-Control", "private, no-store")
            resposta.set_header("Cross-Origin-Resource-Policy", "same-origin")
            return resposta


def site(api):
    servidor = bottle.Bottle()
    web = Path(__file__).resolve().parent / "web"

    @servidor.get("/previa/<nome>")
    def pdf(nome):
        return api._previa.servir(nome)

    @servidor.get("/")
    @servidor.get("/<arquivo:path>")
    def recurso(arquivo="index.html"):
        if not (web / arquivo).resolve().is_relative_to(web):
            bottle.abort(404)
        if arquivo == "index.html":                 # já nasce com a cor escolhida, sem piscar
            a = api.aparencia()
            return (web / arquivo).read_text("utf-8").replace("<html ", f'<html data-cor="{a["cor"]}" data-tema="{a["tema"]}" ', 1)
        return bottle.static_file(arquivo, root=str(web))

    return servidor
