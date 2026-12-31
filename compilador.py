"""Compilação incremental do QuimTex. Mantém PDF e SyncTeX junto do principal."""
import os
import re
import shutil
from pathlib import Path


TEX = Path(__file__).resolve().parent / "runtime/tex/miktex/bin/x64"


def ferramenta(nome):
    # No Windows a resolução do executável pode preceder o PATH fornecido ao filho.
    local = TEX / (nome + ".exe")
    return str(local) if local.is_file() else shutil.which(nome, path=ambiente()["PATH"]) or nome


def ambiente():
    env = dict(os.environ, PYTHONUTF8="1")
    caminhos = [env.get("PATH", "")]
    if (TEX / "pdflatex.exe").is_file():
        caminhos.insert(0, str(TEX))
    elif not shutil.which("pdflatex"):
        caminhos.append(str(Path(env.get("LOCALAPPDATA", "")) / "Programs/MiKTeX/miktex/bin/x64"))
    if not shutil.which("perl"):
        perl = Path(env.get("ProgramFiles", r"C:\Program Files")) / "Git/usr/bin/perl.exe"
        if perl.exists():
            caminhos.append(str(perl.parent))
    env["PATH"] = os.pathsep.join(caminhos)
    return env


OPCOES = ["-disable-installer", "-no-shell-escape", "-synctex=1", "-interaction=nonstopmode",
          "-file-line-error", "--max-print-line=10000"]


# O latexmk custa 3 a 4 s a cada edição. Só entra para o que as passadas de compilar() não fazem: biblatex e índice remissivo.
PRECISA_MK = re.compile(r"\\(?:addbibresource|printbibliography|makeindex|printindex)\b")


def data(arquivo):
    return arquivo.stat().st_mtime_ns if arquivo.is_file() else None


_citado = {}                                      # principal -> o que o último BibTeX sem erro leu


def citacoes(principal):
    """Citações dos .aux e datas dos .bib e .bst. Sem mudança aqui, repetir o BibTeX daria o mesmo .bbl."""
    pasta, linhas = principal.parent, []
    fila = [principal.with_suffix(".aux")]
    for aux in fila:
        if aux.is_file():
            texto = aux.read_text("utf-8", "replace")
            linhas += re.findall(r"^\\(?:citation|bibdata|bibstyle)\{.*", texto, re.M)
            fila += [pasta / n for n in re.findall(r"^\\@input\{(.+?)\}", texto, re.M)]
    nomes = [n + ext for tipo, ext in (("bibdata", ".bib"), ("bibstyle", ".bst"))
             for l in linhas if l.startswith("\\" + tipo) for n in l[l.index("{") + 1:-1].split(",")]
    return linhas, [data(pasta / n) for n in nomes]


def sem_deslocamento(aux):
    """Posições das setas curvas em relação ao começo do seu \\mecanismo: se ele só mudou de altura na página, elas já estão certas."""
    grupos = re.split(rb"(?m)^\\relax ?%mecanismo.*", aux)
    marca = re.compile(rb"\\pgfsyspdfmark ?\{(\w+)\}\{(-?\d+)\}\{(-?\d+)\}")
    for i, g in enumerate(grupos[1:], 1):
        if m := marca.search(g):
            x, y = int(m[2]), int(m[3])
            grupos[i] = marca.sub(lambda n: b"%s %d %d" % (n[1], int(n[2]) - x, int(n[3]) - y), g)
    return b"".join(grupos)


def compilar(principal, textos, rodar, parado, adiantada=lambda: None, rapido=False):
    """Com rapido, para na passada adiantada; o motor "parcial" avisa que ainda falta acertar as referências."""
    pasta = principal.parent
    pdf = principal.with_suffix(".pdf")
    log = principal.with_suffix(".log")
    antes = data(pdf)
    caminho = ambiente()["PATH"]
    precisa_mk = PRECISA_MK.search(textos)
    latexmk = (TEX / "latexmk.exe").is_file() if TEX.is_dir() else shutil.which("latexmk", path=caminho)
    usar_mk = (precisa_mk and latexmk and shutil.which("perl", path=caminho)
               and re.fullmatch(r"[\w][\w .-]*", principal.name))
    if usar_mk:
        motor = "-pdflatex=pdflatex " + " ".join(OPCOES) + " %O %S"
        args = ["latexmk", "-norc", "-pdf", motor, principal.name]
        codigo, saida = rodar(args, pasta)
        if parado():
            return "", False, "latexmk"
        if not codigo or log.is_file() and "return code" in saida:
            texto = log.read_text("utf-8", "replace") if log.exists() else saida
            if codigo:
                texto += "\n! O latexmk encontrou erros. Consulte o log completo.\n" + saida[-1000:] if "Output written on" not in texto and not re.search(r"^! |\.tex:\d+:", texto, re.M) else ""
            return texto, not codigo and pdf.exists(), "latexmk"

    # Sem Perl ou com falha de inicialização, usa o pdfLaTeX diretamente.
    args = ["pdflatex", *OPCOES, "-recorder", "./" + principal.name]
    def auxiliares():                                   # as linhas do sumário só importam quando chegam ao .toc, .lof ou .lot
        return [sem_deslocamento(re.sub(rb"(?m)^\\@writefile.*", b"", p.read_bytes())) for p in (principal.with_suffix(ext) for ext in (".aux", ".toc", ".out", ".lof", ".lot", ".bbl")) if p.exists()]

    bibliografia = ""
    tem_bib = re.search(r"^[^%\n]*\\bibliography\{", textos, re.M)
    for passada in range(5):
        anterior = auxiliares()
        pronta = not passada and adiantada()
        if parado():                                    # Parar durante a adiantada não pode virar uma compilação normal
            return "", False, "pdfLaTeX"
        codigo, saida = pronta or rodar(args, pasta)
        texto = log.read_text("utf-8", "replace") if log.exists() else saida
        if parado() or codigo:
            break
        if tem_bib and not passada:
            chave = citacoes(principal)
            if _citado.get(principal) != chave or not principal.with_suffix(".bbl").exists():
                _citado.pop(principal, None)
                erro, bib = rodar(["bibtex", principal.stem], pasta)
                if parado():
                    break
                if erro:
                    bibliografia = "\n! Falha no BibTeX.\n" + bib
                else:
                    _citado[principal] = chave
        if not re.search(r"Rerun (?:to get|LaTeX)", texto) and anterior == auxiliares():
            break
        if rapido and pronta:
            return texto + bibliografia, data(pdf) != antes, "parcial"
    return texto + bibliografia, not codigo and data(pdf) != antes, "pdfLaTeX"


def lidos(principal, raiz):
    """Arquivos do projeto que o último LaTeX abriu. Descarta pelo texto os da instalação, que são centenas."""
    base = os.path.normcase(raiz) + os.sep
    nomes = set(re.findall(r"^INPUT (.+)$", principal.with_suffix(".fls").read_text("utf-8", "replace"), re.M))
    locais = (principal.parent / n for n in nomes if not os.path.isabs(n) or os.path.normcase(os.path.normpath(n)).startswith(base))
    return {p for p in locais if p.resolve().is_relative_to(raiz)}


def dependencias(principal, raiz, inicio, textos=''):
    """Só reutiliza a última compilação se as entradas locais continuam intactas."""
    if not principal.with_suffix(".fls").is_file():
        return {}
    entradas = {principal}
    if re.search(r"\\(?:bibliography|addbibresource|printbibliography|bibliographystyle)\b", textos):
        entradas.update(p for p in raiz.rglob("*") if p.suffix.lower() in (".bib", ".bst"))
    entradas |= lidos(principal, raiz)
    arquivos = {}
    for p in entradas:
        mtime = data(p)
        if mtime is None or (mtime >= inicio and p.suffix not in (".aux", ".out", ".toc", ".bbl", ".lof", ".lot")):
            return {}
        arquivos[p] = mtime
    for ext in (".pdf", ".synctex.gz", ".fls", ".log"):
        p = principal.with_suffix(ext)
        arquivos[p] = data(p)
    return arquivos
