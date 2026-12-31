"""Pré-processador do QuimTex. Também funciona com python quimica/gera.py main.tex."""
import difflib
import os
import re
import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "quimica"

from .balanco import balancear
from .cache import Cache, gravar
from .fontes import fontes
from .nome2tex import Opsin, desenhar
from .nomes_pt import EXIBIR, sem_acento
from .propriedades import especie, ficha, propriedades, percentual, ELEMENTOS
from .eletrons import distribuicao
from .estrutural import estrutura, lewis, COMUNS
from .linear import bastao, digitada, linear
from . import mecanismo, projecoes, reacao
from .anel import anel, com_anel

MARCA = "% Gerado pelo QuimTex. Edite os comandos no arquivo de origem."
MARCA_ANTERIOR = MARCA.replace("QuimTex", "Folha")
ANTIGO = r"\newcommand\quimica[1]{\csname q@#1\endcsname}"
DESENHO = r"""\RequirePackage{graphicx}
\providecommand{\folhadireita}[2]{#1#2}
\providecommand{\folhaesquerda}[2]{#2#1}
\newsavebox{\folhacaixa}
\providecommand{\folhalimite}[3]{%
  \begingroup
  \sbox{\folhacaixa}{\folhabusca{#2}{#3}}%
  \ifdim\wd\folhacaixa>#1\relax
    \ifvmode\noindent\fi
    \sbox{\folhacaixa}{\resizebox{#1}{!}{\usebox{\folhacaixa}}}%
  \fi
  \ensuremath{\vcenter{\hbox{\usebox{\folhacaixa}}}}% desenhos lado a lado se alinham pelo meio
  \endgroup}
% Entre dois desenhos com um espaço comum no meio entra mais 1em: colados, parecem uma molécula só.
% Cada desenho termina com um kern de 1sp, que é como o seguinte o reconhece.
\newcommand{\folhavizinho}[1]{%
  \ifhmode\ifdim\lastskip>0pt \ifdim\lastskip<.9em
    \begingroup\skip0=\lastskip \unskip
    \ifnum\lastkern=1 \hskip0pt plus10em\penalty0\hskip0pt plus-10em\hskip1em\relax\fi % a linha pode acabar aqui
    \hskip\skip0\relax\endgroup
  \fi\fi\fi
  #1\ifhmode\kern1sp\relax\fi}"""
# O texto embaixo do desenho. Num grupo, todos descem até o fim do desenho mais fundo, medido uma vez só.
TEXTO = r"""\newdimen{\folhabaixo}
\newcommand{\folhafolga}{3ex}
\providecommand{\folhamede}[3]{%
  \sbox{\folhacaixa}{\folhalimite{#1}{#2}{#3}}%
  \ifdim\dp\folhacaixa>\folhabaixo \folhabaixo=\dp\folhacaixa\fi}
\providecommand{\folhagrupo}[2]{%
  \ifcsname folha@medida@#1\endcsname\else
    #2\expandafter\xdef\csname folha@medida@#1\endcsname{\the\folhabaixo}%
  \fi
  \folhabaixo=\csname folha@medida@#1\endcsname\relax}
\providecommand{\folhatexto}[4]{%
  \begingroup
  \folhabaixo=0pt
  \edef\folhachave{folha@grupo@\detokenize{#2@#3@#4}}%
  \ifcsname\folhachave @\the\inputlineno\endcsname\edef\folhachave{\folhachave @\the\inputlineno}\fi
  \ifcsname\folhachave\endcsname\csname\folhachave\endcsname\fi
  \begin{tabular}[t]{@{}c@{}}\folhalimite{#1}{#2}{#3}\rule[-\folhabaixo]{0pt}{0pt}\\ \noalign{\vskip1.5ex}#4\\ \noalign{\vskip\folhafolga}\end{tabular}%
  \endgroup}"""
DESENHOS = ("quimica", "reacao", "estrutura", "mecanismo", *projecoes.PROJECOES)
# Larga demais, a reação vira um parágrafo: quebra de preferência antes de uma seta e, se preciso, antes de um +.
REACAO = r"""\newlength{\folhalargura}
\newlength{\folhamaximo}
\providecommand{\folhaitem}[1]{%
  \begingroup
  \sbox{\folhacaixa}{#1}%
  $\vcenter{\hbox{\ifdim\wd\folhacaixa>\folhamaximo
    \resizebox{\folhamaximo}{!}{\usebox{\folhacaixa}}%
  \else\usebox{\folhacaixa}\fi}}$%
  \endgroup}
\providecommand{\reacao}[2][\linewidth]{\folhareacao{reacao}{#1}{#2}}
\providecommand{\mecanismo}[2][\linewidth]{%
  \begingroup
  \csname if@filesw\endcsname\write\csname @auxout\endcsname{\relax\csname @percentchar\endcsname mecanismo}\fi
  \def\folhaitem##1{$\vcenter{\hbox{##1}}$}% reduzir o desenho tiraria as setas curvas do lugar
  \folhareacao{mecanismo}{#1}{#2}%
  \endgroup}
\providecommand{\folhareacao}[3]{%
  \begingroup
  \setlength{\folhalargura}{#2}%
  \setlength{\folhamaximo}{\maxdimen}%
  \sbox{\folhacaixa}{\folhabusca{#1}{#3}}%
  \ifdim\wd\folhacaixa>\folhalargura
    \setlength{\folhamaximo}{.8\folhalargura}%
    \ifhmode\hfil\penalty0\hfilneg\fi
    \ifvmode\noindent\fi
    \parbox{\folhalargura}{\raggedright\hangindent=1.5em \hangafter=1
      \lineskiplimit=1em \lineskip=1em
      \noindent\folhabusca{#1}{#3}}%
  \else\usebox{\folhacaixa}\fi
  \endgroup}"""
BUSCA = r"""\providecommand{\folhabusca}[2]{%
  \ifcsname folha@#1@\detokenize{#2}\endcsname
    \csname folha@#1@\detokenize{#2}\endcsname
  \else\textbf{[verifique o comando]}\fi}"""


def gerado(arquivo):
    """O quimica.tex é nosso, e não um arquivo escrito à mão?"""
    with arquivo.open(encoding="utf-8-sig", errors="replace") as f:
        return f.readline().strip() in (MARCA, MARCA_ANTERIOR, ANTIGO)


def sugestao(nome):
    candidatos = difflib.get_close_matches(sem_acento(nome), EXIBIR, n=1, cutoff=.72)
    return f" Você quis dizer “{EXIBIR[candidatos[0]]}”?" if candidatos else ""


def montar(resultados):
    comandos = sorted({cmd for cmd, _ in resultados})
    linhas = [MARCA]
    if "lewis" in comandos or "newman" in comandos:
        linhas.append(r"\RequirePackage{tikz}")
    if any(cmd in comandos for cmd in DESENHOS):
        linhas.append(r"\RequirePackage{chemfig}")
        if any(r"\mcf" in valor for valor in resultados.values()):
            linhas.append(r"\RequirePackage{mol2chemfig}")
        linhas += [DESENHO, TEXTO]
    if "reacao" in comandos or "mecanismo" in comandos:
        linhas.append(REACAO)
    if any(cmd in comandos for cmd in ("formula", "balancear", "condensada", "reacao", "mecanismo")):
        linhas.append(r"\RequirePackage[version=4]{mhchem}")
    linhas.append(BUSCA)
    for cmd in comandos:
        if cmd in ("quimica", "estrutura", *projecoes.PROJECOES):
            # !o: o texto de baixo só vale colado na chave, e o espaço depois do desenho não some
            linhas.append(rf"\ProvideDocumentCommand{{\{cmd}}}{{O{{\linewidth}} m !o}}{{\folhavizinho{{\IfNoValueTF{{#3}}{{\folhalimite{{#1}}{{{cmd}}}{{#2}}}}{{\folhatexto{{#1}}{{{cmd}}}{{#2}}{{#3}}}}}}}}")
        elif cmd not in ("reacao", "mecanismo"):
            linhas.append(rf"\providecommand{{\{cmd}}}[1]{{\folhabusca{{{cmd}}}{{#1}}}}")
    for (cmd, nome), valor in sorted(resultados.items()):
        linhas.append(rf"\expandafter\def\csname folha@{cmd}@\detokenize{{{nome}}}\endcsname{{{valor}}}")
    return "\n".join(linhas) + "\n"


def alinhados(usos):
    """Linhas que dizem, para cada desenho com texto, quais outros ficam ao lado dele."""
    grupos, lugares = {}, {}
    for u in usos:
        if u.texto and not re.search(r"(?<!\\)%", u.texto):
            grupos.setdefault(u.grupo, []).append(u)
    for n, grupo in grupos.items():
        medidas = "".join(dict.fromkeys(rf"\folhamede{{{u.largura or r'\linewidth'}}}{{{u.comando}}}{{{u.nome}}}" for u in grupo))
        for u in grupo:
            lugares.setdefault(f"{u.comando}@{u.nome}@{u.texto}", {})[u.linha] = rf"\folhagrupo{{{n}}}{{{medidas}}}" if len(grupo) > 1 else ""
    linhas = []
    for chave, onde in lugares.items():
        if any(onde.values()):
            # repetido em outro lugar, vale o número da linha; dentro do argumento de um comando ele não bate, e fica o geral
            linhas.append((chave, next(filter(None, onde.values()))))
            linhas += [(f"{chave}@{linha}", valor) for linha, valor in onde.items() if len(onde) > 1]
    return [rf"\expandafter\def\csname folha@grupo@\detokenize{{{chave}}}\endcsname{{{valor}}}" for chave, valor in linhas]


class Gerador:
    def __init__(self, caminho):
        self.caminho = caminho
        self.cache = None
        self.motor = Opsin()
        self.ultimo = None

    def preparar(self, principal, usos, inclui):
        if not usos and not inclui:
            return []
        destino = principal.with_name("quimica.tex")
        if destino.is_symlink():
            raise ValueError("O arquivo quimica.tex não pode ser um link.")
        if destino.exists():
            if destino.stat().st_size and not gerado(destino):
                if inclui and not usos:
                    return []
                raise ValueError("Já existe um quimica.tex escrito à mão. Renomeie-o para preservar o conteúdo.")
        chaves = frozenset((u.comando, u.nome) for u in usos)
        if self.ultimo and self.ultimo[0] == chaves:
            conteudo, falhas = self.ultimo[1:]
        else:
            conteudo, falhas = self.calcular(chaves)
            self.ultimo = chaves, conteudo, falhas
        gravar(destino, "\n".join([conteudo.rstrip("\n"), *alinhados(usos)]) + "\n")
        return [(u, falhas[u.comando, u.nome]) for u in usos if (u.comando, u.nome) in falhas]

    def calcular(self, chaves):
        resultados, falhas = {}, {}
        simples = {n: especie(n.strip()) for cmd, n in chaves if cmd in ("formula", "massa", "percentual")}
        nomes = sorted({c for cmd, n in chaves if cmd == "reacao" for c in reacao.compostos(n) if not com_anel(c)}
                       | {c for cmd, n in chaves if cmd == "mecanismo" for c in mecanismo.compostos(n) if not com_anel(c)}
                       | {n.strip() for cmd, n in chaves if cmd not in ("balancear", "iupac", "condensada", "reacao", "distribuicao", "mecanismo", *projecoes.PROJECOES) and n.strip()
                        and not (cmd in ("formula", "massa", "percentual") and simples[n])
                        and not (cmd in ("quimica", "estrutura") and digitada(n))
                        and not (cmd == "quimica" and com_anel(n))
                        and not (cmd in ("lewis", "estrutura") and n.strip() in COMUNS)}
                       )
        if nomes and self.cache is None:
            self.cache = Cache(self.caminho)
        dados = self.cache.buscar(nomes) if self.cache else {}
        novos = [n for n in nomes if n not in dados]
        if novos:
            for n, s in self.motor.resolver(novos).items():
                dados[n] = {"smiles": s}
        mudou = bool(novos)

        def calculado(cmd, nome):
            nonlocal mudou
            if cmd == "quimica" and com_anel(nome):
                return anel(nome)
            item = dados[nome]
            if not item["smiles"]:
                raise ValueError(f"Nome não reconhecido: “{nome}”." + sugestao(nome))
            if cmd not in item:
                if cmd == "quimica":
                    item[cmd] = desenhar(item["smiles"])
                else:
                    item.update(propriedades(item["smiles"]))
                mudou = True
            return item[cmd]

        for cmd, arg in sorted(chaves):
            nome = arg.strip()
            try:
                if not nome:
                    raise ValueError(f"Preencha o argumento de \\{cmd}.")
                if cmd == "balancear":
                    valor = rf"\ce{{{balancear(nome)}}}"
                elif cmd == "distribuicao":
                    valor = distribuicao(nome)
                elif cmd == "reacao":
                    valor = reacao.montar(nome, lambda n: calculado("quimica", n))
                elif cmd == "mecanismo":
                    valor = mecanismo.montar(nome, lambda n: calculado("quimica", n))
                elif cmd in projecoes.PROJECOES:
                    valor = projecoes.PROJECOES[cmd](nome)
                elif cmd == "quimica" and com_anel(nome):
                    valor = anel(nome)
                elif cmd == "quimica" and digitada(nome):
                    valor = bastao(nome)
                elif cmd == "estrutura":
                    if nome in COMUNS or not digitada(nome):
                        smiles = COMUNS.get(nome) or dados[nome]["smiles"]
                        if not smiles:
                            raise ValueError(f"Nome não reconhecido: “{nome}”." + sugestao(nome))
                        valor = estrutura(smiles)
                    else:
                        valor = linear(nome)
                elif cmd == "lewis":
                    smiles = COMUNS.get(nome) or dados[nome]["smiles"]
                    if not smiles:
                        raise ValueError("Informe uma molécula pelo nome ou uma fórmula simples, como H2O.")
                    valor = lewis(smiles)
                elif cmd == "percentual":
                    if simples[arg]:
                        formula = ELEMENTOS.get(sem_acento(nome), nome)
                    else:
                        smiles = dados[nome]["smiles"]
                        if not smiles:
                            raise ValueError("Confira o nome ou a fórmula do composto.")
                        formula = propriedades(smiles)["formula"][4:-1]
                    valor = percentual(formula)
                elif cmd in ("formula", "massa") and simples[arg]:
                    valor = simples[arg][cmd]
                elif cmd in ("iupac", "condensada"):
                    try:
                        valor = ficha(cmd, nome)
                    except ValueError as erro:
                        raise ValueError(str(erro) + (sugestao(nome) if sem_acento(nome) not in EXIBIR else "")) from erro
                else:
                    valor = calculado(cmd, nome)
                    if not valor:
                        raise ValueError(f"Nenhuma função do catálogo identificada em “{nome}”.")
                resultados[cmd, arg] = valor
            except ValueError as erro:
                falhas[cmd, arg] = str(erro)
                resultados[cmd, arg] = r"\textbf{[verifique " + cmd + "]}"
        if mudou:
            self.cache.salvar(nomes)
        return montar(resultados), falhas


if __name__ == "__main__":
    principal = Path(sys.argv[1]).resolve()
    gerador = Gerador(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "folha-quimica.json")
    try:
        _, usos, inclui = fontes(principal, principal.parent)
        for uso, msg in gerador.preparar(principal, usos, inclui):
            print(f"{uso.arquivo}:{uso.linha}: {msg}")
    finally:
        gerador.motor.fechar()
