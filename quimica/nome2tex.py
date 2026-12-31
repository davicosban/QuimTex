"""OPSIN local. Uma sessão Java por editor, iniciada sob demanda."""
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
from importlib.metadata import distribution, version
from pathlib import Path

if __package__:
    from .nomes_pt import NOMES, sem_acento, traduz
else:
    from nomes_pt import NOMES, sem_acento, traduz


# Resultados do mesmo OPSIN para os nomes cadastrados. Uma nova versão usa
# o interpretador até que a tabela seja atualizada e conferida novamente.
def catalogo():
    dados = json.loads(Path(__file__).with_name("estruturas.json").read_text("utf-8"))
    return dados["smiles"] if dados["py2opsin"] == version("py2opsin") else {}


ESTRUTURAS = catalogo()
OPCOES_JAVA = ("-Xms8m", "-Xmx192m", "-XX:+UseSerialGC", "-XX:TieredStopAtLevel=1")


def java():
    local = Path(__file__).resolve().parents[1] / "runtime/java/bin/java.exe"
    if local.is_file():
        return str(local)
    exe = shutil.which("java")
    if not exe:
        base = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Eclipse Adoptium"
        exe = next(base.glob("*/bin/java.exe"), None)
    if not exe:
        raise RuntimeError("Instale o Java para interpretar novos compostos.")
    return str(exe)


def receber(proc, fila):
    try:
        for linha in proc.stdout:
            fila.put(linha.strip())
    finally:
        fila.put(None)


class Opsin:
    def __init__(self, ociosidade=300):
        self.proc = None
        self._ociosidade = ociosidade
        self._temporizador = None
        self._trava = threading.RLock()

    def iniciar(self):
        jar = next(Path(distribution("py2opsin").locate_file("py2opsin")).glob("opsin-cli*.jar"), None)
        if not jar:
            raise RuntimeError("O arquivo Java do OPSIN não foi encontrado.")
        self.fila = queue.Queue()
        self.proc = subprocess.Popen(
            [java(), *OPCOES_JAVA, "-Dfile.encoding=UTF-8", "-jar", str(jar), "-osmi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=receber, args=(self.proc, self.fila), daemon=True).start()

    def _cancelar_prazo(self):
        if self._temporizador:
            self._temporizador.cancel()
            self._temporizador = None

    def _expirar(self):
        with self._trava:
            if threading.current_thread() is self._temporizador:
                self.fechar()

    def fechar(self):
        with self._trava:
            self._cancelar_prazo()
            proc, self.proc = self.proc, None
        if proc:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdin.close()
            proc.stdout.close()

    def resolver(self, nomes):
        alternativas = {}
        for nome in nomes:
            original = " ".join(nome.split())
            if not original:
                continue
            en = NOMES.get(sem_acento(original))
            alternativas[nome] = [en] if en else [original, traduz(original)]
        consultas = {c: ESTRUTURAS.get(c) for opcoes in alternativas.values() for c in opcoes if c}
        novos = [c for c, valor in consultas.items() if valor is None]
        if novos:
            consultas.update(self._consultar(novos))
        return {n: next((consultas[c] for c in opcoes if consultas.get(c)), "")
                for n, opcoes in alternativas.items()}

    def _consultar(self, nomes):
        # A compilação é serializada pelo editor. O botão Parar precisa poder
        # fechar o processo enquanto a thread de compilação aguarda uma resposta.
        consultas = {}
        with self._trava:
            self._cancelar_prazo()
            if not self.proc or self.proc.poll() is not None:
                self.fechar()
                self.iniciar()
            proc, fila = self.proc, self.fila
        try:
            proc.stdin.write("\n".join(nomes) + "\n")
            proc.stdin.flush()
            for c in nomes:
                consultas[c] = fila.get(timeout=25)
                if consultas[c] is None:
                    raise RuntimeError("O Java encerrou antes de concluir as estruturas.")
        except (queue.Empty, OSError, ValueError, RuntimeError) as erro:
            self.fechar()
            raise RuntimeError("O OPSIN não respondeu. Tente recompilar.") from erro
        with self._trava:
            if proc is self.proc:
                self._temporizador = threading.Timer(self._ociosidade, self._expirar)
                self._temporizador.daemon = True
                self._temporizador.start()
        return consultas


def desenhar(smiles):
    from mol2chemfigPy3 import mol2chemfig
    desenho = mol2chemfig(smiles, inline=True, aromatic=False, show_carbon=smiles == "C")
    if not desenho or not desenho.startswith(r"\chemfig{"):
        raise ValueError("Não foi possível desenhar esta estrutura.")
    # Usa os equivalentes do chemfig para não exigir mol2chemfig.sty.
    for antes, depois in ((r"\mcfabove", r"\chemabove"), (r"\mcfbelow", r"\chembelow"),
                           (r"\mcfright", r"\folhadireita"), (r"\mcfleft", r"\folhaesquerda"),
                           (r"\mcfplus", r"\oplus"), (r"\mcfminus", r"\ominus")):
        desenho = desenho.replace(antes, depois)
    return desenho


def chemfig(nome):
    motor = Opsin()
    try:
        smiles = motor.resolver([nome]).get(nome)
        if not smiles:
            sys.exit(f"Nome não reconhecido: {nome}")
        return desenhar(smiles)
    finally:
        motor.fechar()


if __name__ == "__main__":
    print(chemfig(" ".join(sys.argv[1:])))

