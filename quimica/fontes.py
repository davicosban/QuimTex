"""Percorre apenas inclusões literais alcançáveis pelo arquivo principal."""
import re
from dataclasses import dataclass
from pathlib import Path

COMANDOS = ("quimica", "formula", "massa", "iupac", "funcao", "condensada", "balancear", "percentual", "lewis", "reacao", "estrutura", "distribuicao", "mecanismo", "newman", "fischer", "cadeira")
TOKEN = re.compile(
    r"%[^\n]*|\\\\|\\%|\\verb\*?([^a-zA-Z\s]).*?\1|"
    r"\\begin\{(verbatim\*?|lstlisting|minted|comment)\}[\s\S]*?\\end\{\2\}|"
    r"\\(?P<cmd>input|include|" + "|".join(COMANDOS) +
    r")\s*(?:\[(?P<largura>[^\]]*)\]\s*)?\{(?P<arg>[^{}]*)\}(?:\[(?P<texto>(?:[^\[\]{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\])?|\\input\s+(?P<solto>[^\s%{}]+)|\\end\{document\}|"
    r"(?P<separa>\n[ \t]*\n|\\(?:par|item|newline|(?:sub)*section)\b|\\(?:begin|end)\{)")


@dataclass(frozen=True)
class Uso:
    arquivo: Path
    linha: int
    comando: str
    nome: str
    largura: str = ""
    texto: str = ""                               # o que vai embaixo do desenho: \\quimica{benzeno}[Benzeno]
    grupo: int = 0                                # desenhos do mesmo parágrafo ou da mesma linha da tabela


def fontes(principal, raiz, indice=None):
    textos, usos = {}, []
    atual = {}
    gerado = (principal.parent / "quimica.tex").resolve()
    inclui = False
    grupo = 0
    selecionados = None

    def visitar(p):
        nonlocal inclui, selecionados, grupo
        if p in textos or not p.is_relative_to(raiz) or not p.is_file():
            return
        info = p.stat()
        chave = (info.st_mtime_ns, info.st_size)
        anterior = indice.get(p) if indice is not None else None
        if anterior and anterior[0] == chave:
            _, texto, tokens = anterior
        else:
            texto = p.read_text("utf-8-sig", "replace")
            tokens = list(TOKEN.finditer(texto))
        textos[p] = texto
        atual[p] = chave, texto, tokens
        if p == principal:
            pre = re.sub(r"(?<!\\)%.*", "", texto.split(r"\begin{document}", 1)[0])
            lista = re.search(r"\\includeonly\s*\{([^{}\\]*)\}", pre)
            if lista:
                selecionados = {n.strip().removesuffix(".tex") for n in lista[1].split(",")}
        linha, pos = 1, 0
        for m in tokens:
            if m[0] == r"\end{document}":
                break
            if m["separa"] or m[0] == "\\\\":
                grupo += 1
            cmd = m["cmd"] or ("input" if m["solto"] else None)
            if not cmd:
                continue
            linha += texto.count("\n", pos, m.start())
            pos = m.start()
            arg = m["solto"] or m["arg"]
            if cmd in ("input", "include"):
                arquivo = arg.strip().strip('"')
                if not arquivo or any(c in arquivo for c in "\\#%:") or Path(arquivo).is_absolute():
                    continue
                if cmd == "include" and selecionados is not None and arquivo.removesuffix(".tex") not in selecionados:
                    continue
                alvo = principal.parent / arquivo
                if not alvo.suffix:
                    alvo = alvo.with_suffix(".tex")
                alvo = alvo.resolve()
                if alvo == gerado:
                    inclui = True
                elif alvo.suffix.lower() == ".tex":
                    visitar(alvo)
            elif not any(c in arg for c in "\\#%"):
                usos.append(Uso(p, linha, cmd, re.sub(r"\s+", " ", arg), m["largura"] or "", re.sub(r"\s+", " ", m["texto"] or ""), grupo))

    visitar(principal)
    if indice is not None:
        indice.clear()
        indice.update(atual)
    return "\n".join(textos.values()), usos, inclui
