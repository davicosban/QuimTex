"""Adianta a compilação: enquanto se edita, dois pdfLaTeX esperam com os pacotes já lidos.

O "pronto" já leu o preâmbulo e parou em \\begin{document}: falta só o texto. O "base" parou depois dos pacotes:
serve quando o resto do preâmbulo muda, e vira o próximo pronto. Se nenhum serve, a compilação normal assume.
"""
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import compilador

INICIO = re.compile(r"^[^%\n]*?(?=\\begin\{document\})", re.M)
DADO = r"\expandafter\def\csname folha@"               # linhas do quimica.tex que mudam a cada molécula
AUXILIARES = (".aux", ".toc", ".out", ".lof", ".lot", ".bbl", ".nav", ".snm")
PACOTES = re.compile(r"^[^%\n]*\\(?:documentclass|usepackage|RequirePackage|input)\b.*\n", re.M)
# As fontes comuns já ficam carregadas: abri-las custava metade da passada.
FONTES = r"""{\makeatletter\setbox0\hbox{\@for\qta:=tiny,scriptsize,footnotesize,small,normalsize,large,Large,LARGE\do{%
  {\csname\qta\endcsname x\textbf{x}\textit{x}\textsf{x\textbf{x}}\texttt{x}$x_{x_x}$}}%
  \ifdefined\ce\ce{2 A^2+ -> B v}\fi}}%
"""
# O graphics só carrega este em \\begin{document}; no formato, sai de graça.
IMAGENS = r"\makeatletter\@ifpackageloaded{graphics}{\RequirePackage{epstopdf-base}}{}\makeatother" "\n"
# Depois do sinal, relê o principal e pula até \begin{document}:
# assim as linhas dos erros e do SyncTeX são as do arquivo verdadeiro.
ROTEIRO = r"""\read16 to\qta
\input{qtpre.tex}%%
%s\makeatletter\let\qtler\@@input\makeatother
\def\qtdoc{document}%%
\long\def\qtpula#1\begin#2{\def\qta{#2}\ifx\qta\qtdoc\else\expandafter\qtpula\fi}%%
\read16 to\qta
\nonstopmode
\input{qtdados.tex}%%
\typeout{QTCORPO}%%
\expandafter\qtpula\qtler ./%s
"""


def quimica(pasta):
    p = pasta / "quimica.tex"
    linhas = p.read_text("utf-8", "replace").splitlines() if p.is_file() else []
    return [l for l in linhas if not l.startswith(DADO)], [l for l in linhas if l.startswith(DADO)]


def auxiliares(principal):
    """Os do principal e os .aux dos capítulos, por caminho relativo."""
    nomes = [principal.stem + e for e in AUXILIARES]
    aux = principal.with_suffix(".aux")
    if aux.is_file():
        nomes += re.findall(r"^\\@input\{(.+?)\}", aux.read_text("utf-8", "replace"), re.M)
    return [n for n in nomes if (principal.parent / n).is_file()]


def lidos(principal, raiz, preambulo):
    """Arquivos do projeto que o preâmbulo pode ter lido, com a data. Na dúvida, inclui."""
    todos = {p for p in compilador.lidos(principal, raiz)
             if p.name not in (principal.name, "quimica.tex") and p.suffix not in AUXILIARES}
    usados, texto = {p for p in todos if p.suffix != ".tex"}, preambulo
    while novos := {p for p in todos - usados if p.stem in texto}:
        usados |= novos
        texto += "".join(p.read_text("utf-8", "replace") for p in novos)
    return sorted((str(p), compilador.data(p)) for p in usados)


def retrato(principal, raiz):
    """Tudo de que depende o que já foi lido; None se este documento não serve."""
    if not re.fullmatch(r"\w[\w.-]*", principal.name, re.A) or not all(principal.with_suffix(e).is_file() for e in (".aux", ".fls", ".pdf")):
        return None
    texto = principal.read_text("utf-8-sig")
    m = INICIO.search(texto)
    if not m or compilador.PRECISA_MK.search(texto):
        return None
    pre = texto[:m.end()]
    return (principal, pre, quimica(principal.parent)[0], lidos(principal, raiz, pre),
            [(n, compilador.data(principal.parent / n)) for n in auxiliares(principal)])


def limpar(proc, pasta):
    proc.wait()
    try:
        proc.stdin.close()
    except OSError:
        pass                                               # o processo já tinha saído
    pasta.cleanup()


def vivo(passada):
    return passada and passada[0].poll() is None


def soltar(passada, matar=True):
    if passada:
        if matar:
            passada[0].kill()
        threading.Thread(target=limpar, args=passada).start()      # o PDF não espera a faxina


def esperar(proc, fls, limite):
    """O .fls é o último arquivo que o LaTeX fecha; dali até o processo sair são mais 70 ms à toa."""
    fim = time.monotonic() + limite
    while proc.poll() is None:
        try:
            return fls.rename(fls.with_name("qtfim")).rename(fls)      # o Windows recusa enquanto estiver aberto
        except OSError:
            if time.monotonic() > fim:
                raise subprocess.TimeoutExpired("pdflatex", limite) from None
            time.sleep(.004)


def sinal(proc):
    proc.stdin.write(b"\n")
    proc.stdin.flush()


def formatar(principal, pacotes):
    """Guarda classe, pacotes e fontes já lidos num formato do pdfLaTeX, que abre em um terço do tempo."""
    pasta = tempfile.TemporaryDirectory(prefix="quimtex-", ignore_cleanup_errors=True)
    saida = Path(pasta.name)
    (saida / "qtfmt.tex").write_text(pacotes + IMAGENS + FONTES + "\\dump\n", "utf-8")
    try:
        subprocess.run([compilador.ferramenta("pdflatex"), "-ini", *compilador.OPCOES, "-recorder",
                        "-output-directory=" + saida.as_posix(), "&pdflatex", (saida / "qtfmt.tex").as_posix()],
                       cwd=principal.parent, env=compilador.ambiente(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=60, creationflags=subprocess.CREATE_NO_WINDOW)
        falhou = re.search(r"^!|^\S*:\d+: ", (saida / "qtfmt.log").read_text("utf-8", "replace"), re.M)
    except (OSError, subprocess.TimeoutExpired):
        falhou = True
    if falhou:
        (saida / "qtfmt.fmt").unlink(missing_ok=True)       # pacote que não aceita formato: segue lendo tudo
    return pasta


class Espera:
    def __init__(self):
        self._trava, self._preparando = threading.Lock(), threading.Lock()
        self._base = self._pronto = self._retrato = self._prazo = None      # base e pronto: (processo, pasta)
        self._formato = self._chave = None                  # pasta do qtfmt.fmt e de que ele depende
        self._vez = 0

    def pronta(self):
        return self._pronto is not None

    def encerrar(self, tudo=True):
        with self._trava:
            self._vez += 1
            if self._prazo:
                self._prazo.cancel()
            for passada in filter(None, (self._base, self._pronto)):
                soltar(passada)
                passada[0].wait()                           # só então a pasta do projeto fica livre
            self._base = self._pronto = None
            if tudo and self._formato:
                self._formato.cleanup()
                self._formato = self._chave = None

    def _serve(self, novo):
        """O formato atual vale enquanto o preâmbulo começar pelo que ele guardou."""
        c = self._chave
        return c and c[0] == novo[0] and novo[1].startswith(c[1]) and c[2:] == novo[2:4]

    def _abrir(self):
        principal = self._chave[0]
        pasta = tempfile.TemporaryDirectory(prefix="quimtex-", ignore_cleanup_errors=True)
        saida, fmt = Path(pasta.name), Path(self._formato.name) / "qtfmt.fmt"
        (saida / "qt.tex").write_text(ROTEIRO % ("" if fmt.is_file() else FONTES, principal.name), "utf-8")
        opcoes = [o.replace("nonstopmode", "scrollmode") for o in compilador.OPCOES]      # o \read exige
        if fmt.is_file():
            opcoes.insert(0, "-fmt=" + fmt.as_posix())
        with open(saida / "qtsaida.txt", "wb") as f:
            return subprocess.Popen(
                [compilador.ferramenta("pdflatex"), *opcoes, "-recorder", "-jobname=" + principal.stem,
                 "-output-directory=" + saida.as_posix(), (saida / "qt.tex").as_posix()],
                cwd=principal.parent, env=compilador.ambiente(), stdin=subprocess.PIPE, stdout=f,
                stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW), pasta

    def _avancar(self, novo):
        """O base lê o resto do preâmbulo e vira o pronto."""
        soltar(self._pronto)
        self._pronto, self._base = self._base if vivo(self._base) else self._abrir(), None
        self._retrato = novo
        principal, pre, _, _, aux = novo
        saida = Path(self._pronto[1].name)
        for nome, _ in aux:
            (saida / nome).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(principal.parent / nome, saida / nome)
        if (Path(self._formato.name) / "qtfmt.fmt").is_file():
            pre = pre[len(self._chave[1]):]
        (saida / "qtpre.tex").write_text(pre + "\\begin{document}\n", "utf-8")
        sinal(self._pronto[0])

    def preparar(self, principal, raiz, minutos=1.5, exato=False):
        """Deixa os dois processos à espera. Com exato, refaz o formato se a lista de pacotes cresceu."""
        if not self._preparando.acquire(blocking=False):
            return
        try:
            vez, novo = self._vez, retrato(principal, raiz)
            if not novo:
                return
            pacotes = novo[1][:max((m.end() for m in PACOTES.finditer(novo[1])), default=0)]
            formato = None
            if not self._serve(novo) or exato and self._chave[1] != pacotes:
                formato = formatar(principal, pacotes)      # leva uns 2 s; fora da trava, para não segurar a compilação
            with self._trava:
                if vez != self._vez:                        # o projeto fechou enquanto isso
                    if formato:
                        formato.cleanup()
                    return
                if formato:
                    soltar(self._base)
                    soltar(self._pronto)
                    self._base = self._pronto = None
                    if self._formato:
                        self._formato.cleanup()
                    self._formato, self._chave = formato, (principal, pacotes, *novo[2:4])
                if not vivo(self._pronto) or self._retrato != novo:
                    self._avancar(novo)
                if not vivo(self._base):
                    self._base = self._abrir()
                if self._prazo:
                    self._prazo.cancel()
                self._prazo = threading.Timer(minutos * 60, self.encerrar, (False,))
                self._prazo.daemon = True
                self._prazo.start()
        except (OSError, ValueError):
            pass                                            # é só um adiantamento: a compilação normal cuida do erro
        finally:
            self._preparando.release()

    def usar(self, principal, raiz, textos, avisar, limite=180):
        """Termina a passada adiantada e traz os arquivos. None pede a compilação normal."""
        with self._trava:
            terminou = False
            try:
                novo = retrato(principal, raiz)
                if not novo or not self._serve(novo):
                    return None
                if not vivo(self._pronto) or self._retrato != novo:
                    self._avancar(novo)
                proc, saida = self._pronto[0], Path(self._pronto[1].name)
                for sub in re.findall(r"\\include\s*\{([^{}]*)/[^/{}]*\}", textos):
                    if ".." in sub or ":" in sub:
                        return None
                    (saida / sub).mkdir(parents=True, exist_ok=True)
                (saida / "qtdados.tex").write_text("\n".join(quimica(principal.parent)[1]) + "\n", "utf-8")
                avisar(proc)
                sinal(proc)
                esperar(proc, (saida / principal.name).with_suffix(".fls"), limite)
                log = (saida / principal.name).with_suffix(".log").read_text("utf-8", "replace")
                antes, marca, corpo = log.partition("QTCORPO")
                codigo = proc.wait(limite) if proc.poll() is not None or re.search(r"^!|^\S*:\d+: ", corpo, re.M) else 0
                if not marca or re.search(r"^!|^\S*:\d+: ", antes, re.M) or codigo and "Output written on" not in log:
                    return None
                for p in saida.rglob("*"):
                    if p.is_file() and not (p.parent == saida and p.name.startswith("qt")):
                        try:
                            os.replace(p, principal.parent / p.relative_to(saida))
                        except OSError:                     # outra unidade, ou arquivo aberto
                            shutil.copyfile(p, principal.parent / p.relative_to(saida))
                lista = Path(self._formato.name) / "qtfmt.fls"
                if lista.is_file():                         # o que veio no formato também é dependência
                    with open(principal.with_suffix(".fls"), "a", encoding="utf-8") as f:
                        f.writelines(l for l in lista.read_text("utf-8", "replace").splitlines(True) if l.startswith("INPUT ") and "qtfmt" not in l)
                terminou = True
                return codigo, log
            except (OSError, ValueError, subprocess.TimeoutExpired):
                return None
            finally:
                soltar(self._pronto, not terminou)
                self._pronto = None
