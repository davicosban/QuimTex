"""QuimTex: editor LaTeX local. Use QuimTex.exe [pasta] para iniciar com o Python local."""
import base64, hashlib, itertools, json, mimetypes, os, pathlib, re, shutil, struct, subprocess, sys, tempfile, threading, time, winreg, zipfile, zlib
import webbrowser
import webview
import ortografia
import compilador
import historico as versoes
import versao as atualizacao
from espera import Espera
from previa import Previa, site
from projetos import Projetos
from quimica.fontes import COMANDOS, fontes
from quimica.nomes_pt import EXIBIR

AQUI = pathlib.Path(__file__).resolve().parent
# Mantém recentes, dicionário e configurações das versões anteriores.
ESTADO = pathlib.Path(os.environ.get("QUIMTEX_ESTADO") or os.environ.get("FOLHA_ESTADO") or pathlib.Path(os.environ["APPDATA"]) / "folha.json")
TEXTO = {".tex", ".bib", ".sty", ".cls", ".txt", ".md", ".py", ".csv", ".dat", ".bst", ".json"}
IMAGEM = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}
OCULTAR = {".aux", ".log", ".gz", ".toc", ".out", ".fls", ".fdb_latexmk", ".lof", ".lot", ".blg",
           ".bbl", ".nav", ".snm", ".vrb"}
SEM_JANELA = subprocess.CREATE_NO_WINDOW

# O começo de todo documento novo: os pacotes comuns, título, autor e data, como no Overleaf.
def inicio(titulo="Título do material", autor="Nome do autor", data=r"\today", extra=""):
    return r"""\documentclass[12pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[brazilian]{babel}
\usepackage[margin=2.5cm]{geometry}
\usepackage{amsmath,amssymb,amsthm,cancel}       % matemática
\usepackage{graphicx,xcolor}                     % imagens e cores
\usepackage{caption,subcaption}                  % legendas e figuras lado a lado
\usepackage{booktabs,multirow,tabularx,enumitem} % tabelas e listas
\usepackage{siunitx}                             % números e unidades
\sisetup{output-decimal-marker={,}}
\usepackage{chemfig}                             % química
\usepackage[version=4]{mhchem}
\input{quimica}
\usepackage[hidelinks]{hyperref}                 % links; deixe por último
""" + extra + rf"""
\title{{{titulo}}}
\author{{{autor}}}
\date{{{data}}}

\begin{{document}}
"""


MODELOS = {
    "Em branco": inicio() + r"""\maketitle

\section{Introdução}

\end{document}
""",
    "Apostila": inicio() + r"""\maketitle
\tableofcontents
\newpage

\section{Introdução}

\section{Desenvolvimento}
\subsection{Contextualização}

\end{document}
""",
    "Lista de exercícios": inicio("Lista de exercícios: título", r"Disciplina \quad|\quad Professor(a) \quad|\quad Turma", extra=r"""\usepackage{etoolbox}

% Escreva cada \resposta logo depois do exercício. O \gabarito imprime todas, já numeradas.
\newcounter{exercicio}
\newcommand{\exercicio}{\par\bigskip\refstepcounter{exercicio}\noindent\textbf{\theexercicio.}\enspace\ignorespaces}
\newcommand{\respostas}{}
\newcommand{\resposta}[1]{\xappto\respostas{\noexpand\item[\theexercicio.]\unexpanded{#1}}}
\newcommand{\gabarito}{\section*{Gabarito}\begin{description}\respostas\end{description}}
""") + r"""\maketitle

\exercicio Identifique a função orgânica de cada composto.
\begin{center}
  \begin{tabular}{c@{\qquad}c@{\qquad}c}
    \quimica[3.5cm]{propan-1-ol} & \quimica[3.5cm]{propanal} & \quimica[3.5cm]{ácido propanoico} \\[3ex]
    (a) & (b) & (c)
  \end{tabular}
\end{center}
\resposta{(a) \funcao{propan-1-ol}; (b) \funcao{propanal}; (c) \funcao{ácido propanoico}.}

\exercicio Faça o balanceamento das equações.
\begin{enumerate}[label=(\alph*)]
  \item \ce{Fe + O2 -> Fe2O3}
  \item \ce{C3H8 + O2 -> CO2 + H2O}
\end{enumerate}
\resposta{(a) \balancear{Fe + O2 -> Fe2O3}; (b) \balancear{C3H8 + O2 -> CO2 + H2O}.}

\exercicio Calcule a massa molar da glicose, \formula{glicose}.
\resposta{\massa{glicose}.}

\exercicio Represente a reação do benzeno com \ce{Br2}, catalisada por \ce{FeBr3}.
\resposta{\reacao[12cm]{benzeno + Br2 ->[FeBr3] bromobenzeno + HBr}}

\newpage
\gabarito   % ponha % no começo desta linha para entregar a lista sem as respostas

\end{document}
""",
    "Prova": inicio("Prova de Química", "Nome do professor(a)", r"\_\_/\_\_/\_\_\_\_", r"""\geometry{margin=2cm}

\newif\ifgabarito
\gabaritofalse   % troque por \gabaritotrue para gerar a prova com as respostas

% \questao{valor} numera a questão. \resposta[linhas]{texto} deixa linhas em branco ou, no gabarito, mostra o texto.
\newcounter{questao}
\newcommand{\questao}[1]{\par\bigskip\refstepcounter{questao}\noindent\textbf{Questão \thequestao} (#1)\enspace\ignorespaces}
\newcount\faltam
\newcommand{\linhas}[1]{\faltam=#1\relax
  \loop\ifnum\faltam>0 \noindent\rule{0pt}{9mm}\hrulefill\par\advance\faltam by -1 \repeat}
\newcommand{\resposta}[2][0]{\par\ifgabarito\medskip\noindent\textbf{Resposta:} #2\par\else\linhas{#1}\fi}
""") + r"""
% O cabeçalho usa o título, o autor e a data de cima.
\makeatletter
{\renewcommand{\arraystretch}{1.6}\noindent
\begin{tabularx}{\linewidth}{|X|p{3cm}|p{4.2cm}|}
  \hline
  \multicolumn{3}{|c|}{\textbf{Nome da escola}} \\ \hline
  \@title & Turma: & Data: \@date \\ \hline
  \multicolumn{2}{|l|}{Professor(a): \@author} & Valor: 10,0 \\ \hline
  \multicolumn{2}{|l|}{Aluno(a):} & Nota: \\ \hline
\end{tabularx}\par}
\makeatother

\bigskip
\noindent\textbf{Instruções:} responda à caneta. Mostre os cálculos. Não é permitido usar o celular.

\questao{2,0 pontos} Dê o nome IUPAC e a função orgânica do composto.
\begin{center}
  \quimica[3cm]{acetona}
\end{center}
\resposta[2]{\iupac{acetona}, uma \funcao{acetona}.}

\questao{2,0 pontos} O composto \ce{CH3COOCH2CH3} pertence a qual função orgânica?
\begin{enumerate}[label=(\alph*),nosep]
  \item Éter
  \item Éster
  \item Cetona
  \item Aldeído
  \item Ácido carboxílico
\end{enumerate}
\resposta{(b).}

\questao{3,0 pontos} Escreva a equação balanceada da combustão completa do etanol, \ce{C2H6O}.
Calcule a massa de \ce{CO2} formada na queima de 92~g de etanol. Massas molares em g/mol: C = 12, H = 1, O = 16.
\resposta[4]{\balancear{C2H6O + O2 -> CO2 + H2O}. Em 92~g há $92/46 = 2$~mol de etanol, que formam 4~mol de \ce{CO2}: $4 \times 44 = 176$~g.}

\questao{3,0 pontos} Represente, com fórmulas estruturais, a reação entre etanol e ácido etanoico em meio ácido.
% Sem número de linhas, o espaço fica livre para o desenho.
\resposta{\par\medskip\reacao{etanol + ácido etanoico <=>[H+] etanoato de etila + água}}

\end{document}
""",
    "Relatório de laboratório": inicio("Síntese do ácido acetilsalicílico",
        r"Nome dos autores\\[1ex] \normalsize Disciplina \quad|\quad Professor(a) \quad|\quad Turma") + r"""\maketitle

% Os dados abaixo são só um exemplo. Troque pelos do seu experimento.
\begin{abstract}
  Diga em poucas linhas o que foi feito, como e qual foi o principal resultado.
\end{abstract}

\section{Introdução}
Apresente a teoria necessária e cite as fontes~\cite{solomons}. A reação estudada foi:
\begin{center}
  \reacao{ácido salicílico + anidrido acético ->[H3PO4][calor] ácido acetilsalicílico + ácido acético}
\end{center}

\section{Objetivo}
Sintetizar o ácido acetilsalicílico e calcular o rendimento da reação.

\section{Materiais e reagentes}
\begin{table}[htbp]
  \centering
  \caption{Reagentes utilizados.}
  \label{tab:reagentes}
  \begin{tabular}{lll}
    \toprule
    Reagente & Massa molar & Quantidade \\
    \midrule
    Ácido salicílico & \massa{ácido salicílico} & 2,00~g \\
    Anidrido acético & \massa{anidrido acético} & 5,0~mL \\
    Ácido fosfórico 85\% & \massa{H3PO4} & 5 gotas \\
    \bottomrule
  \end{tabular}
\end{table}

\noindent Materiais: erlenmeyer de 125~mL, proveta, banho-maria, funil de Büchner e balança.

\section{Procedimento}
\begin{enumerate}
  \item Descreva cada etapa na ordem em que foi feita.
  \item Informe quantidades, temperaturas e tempos.
\end{enumerate}

\section{Resultados e discussão}
O ácido salicílico (Tabela~\ref{tab:reagentes}) é o reagente limitante. A massa teórica do produto é:
\[
  m = \frac{2{,}00~\text{g}}{138{,}12~\text{g/mol}} \times 180{,}16~\text{g/mol} = 2{,}61~\text{g}
\]
Foram obtidos 2,10~g, e o rendimento é dado pela Equação~\ref{eq:rendimento}:
\begin{equation}
  \label{eq:rendimento}
  R = \frac{2{,}10}{2{,}61} \times 100\% = 80{,}5\%
\end{equation}
Discuta as perdas, as fontes de erro e a comparação com a literatura.

% Para pôr uma foto, copie a imagem e use Ctrl+V aqui.

\section{Conclusão}
Responda ao objetivo com base nos resultados.

\begin{thebibliography}{9}
  \bibitem{solomons} SOLOMONS, T. W. G.; FRYHLE, C. B.; SNYDER, S. A. \textbf{Química orgânica}. 12. ed. Rio de Janeiro: LTC, 2018.
\end{thebibliography}

\end{document}
""",
    "Química orgânica": inicio(extra=r"\setchemfig{atom sep=2em, bond offset=1pt, double bond sep=2.5pt}" "\n") + r"""\maketitle

\section{Introdução}
\quimica{etanol}

\end{document}
""",
}


def ler_texto(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return f.read()


def editado(pasta):
    """Quando um arquivo de texto da pasta do projeto mudou pela última vez, em segundos; 0 se não houver."""
    try:
        return max((f.stat().st_mtime for p in ("*.tex", "*.bib", "*/*.tex", "*/*.bib") for f in pathlib.Path(pasta).glob(p) if f.name != "quimica.tex"), default=0)
    except OSError:
        return 0


def gerado(arquivo):
    from quimica.gera import gerado as reconhecer   # traz o gerador só quando há um quimica.tex
    return reconhecer(arquivo)


def gravar(caminho, texto):
    tmp = caminho.with_name(caminho.name + ".folha-tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(texto)
    for tentativa in range(5):                    # no Windows, quem está com o arquivo aberto impede a troca
        try:
            return os.replace(tmp, caminho)
        except PermissionError:
            if tentativa == 4:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(.05)


def extrair_zip(arquivo, destino):
    """Extrai um .zip sem deixar nada escapar de `destino` nem sobrescrever arquivos."""
    destino = destino.resolve()
    with zipfile.ZipFile(arquivo) as z:
        for item in z.infolist():
            alvo = (destino / item.filename).resolve()
            if not alvo.is_relative_to(destino):
                raise ValueError(f"Caminho suspeito no zip: {item.filename}")
            if item.is_dir() or alvo.exists():
                continue
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_bytes(z.read(item))


DICAS = [                                         # mensagem do LaTeX -> explicação
    (r"Undefined control sequence", "Comando desconhecido"),
    (r"File `(.+?)' not found", r"Arquivo ou pacote não encontrado: \1"),
    (r"Environment (\S+) undefined", r"Ambiente desconhecido: \1"),
    (r"Missing \$ inserted", "Falta $ em volta de uma fórmula"),
    (r"Missing [{}] inserted|Missing \\endgroup|Extra }|Too many }'s", "Chaves { } desencontradas"),
    (r"\\begin\{(.+?)\}.* ended by \\end\{(.+?)\}", r"\\begin{\1} foi fechado com \\end{\2}"),
    (r"Runaway argument|File ended while scanning|Paragraph ended before", "Falta fechar uma chave }"),
    (r"Misplaced alignment tab", r"Use \\& para escrever o caractere &"),
    (r"There's no line here to end", r"\\\\ usado onde não há linha para quebrar"),
    (r"no output PDF file produced", "O PDF não foi gerado"),
]


def explicar(msg, contexto):
    for padrao, dica in DICAS:
        m = re.search(padrao, msg)
        if m:
            cmd = re.search(r"(\\[A-Za-z@]+|\\.)\s*$", contexto) if dica == "Comando desconhecido" else None
            return m.expand(dica) + (f": {cmd[1]}" if cmd else "")
    return ""


def erros_do_log(log, pasta, raiz):
    achados, vistos = [], set()
    linhas = log.splitlines()
    for i, linha in enumerate(linhas):
        m = re.match(r"^(.*?\.(?:tex|sty|cls|bib|bbl)):(\d+): (.*)", linha)
        if m:
            alvo = (pasta / m[1]).resolve()
            item = (alvo.relative_to(raiz).as_posix() if alvo.is_relative_to(raiz) else alvo.name,
                    int(m[2]), m[3], "erro")
        elif linha.startswith("! "):
            item = ("", 0, linha[2:], "erro")
        elif re.match(r"(LaTeX|Package \w+) Warning:", linha):
            n = re.search(r"on input line (\d+)", linha)
            item = ("", int(n[1]) if n else 0, linha, "aviso")
        else:
            continue
        # o LaTeX corta a linha seguinte ("l.12 ..." ou "<argument> ...") logo depois do comando com problema
        contexto = "".join(linhas[i + 1:i + 2])
        dica = explicar(item[2], contexto)
        if (item, dica) not in vistos:              # a mesma linha pode ter dois comandos desconhecidos
            vistos.add((item, dica))
            achados.append(dict(zip(("arquivo", "linha", "msg", "tipo"), item), dica=dica))
    return achados


PACOTES = {                                       # pacote -> comandos e ambientes que ele define
    "amsmath": r"\text \eqref \dfrac \tfrac \binom \boxed \operatorname \boldsymbol \iint \iiint \xrightarrow \xleftarrow "
               r"\implies \impliedby \overset \underset \numberwithin \DeclareMathOperator \intertext \tag "
               "align align* alignat alignat* gather gather* multline multline* equation* split aligned gathered "
               "cases matrix pmatrix bmatrix vmatrix Vmatrix Bmatrix smallmatrix",
    "amssymb": r"\mathbb \mathfrak \because \therefore \varnothing \square \blacksquare \nexists \leqslant \geqslant \lesssim \gtrsim",
    "amsthm": r"\theoremstyle \qedhere \qed proof", "mathrsfs": r"\mathscr", "mathtools": r"\coloneqq \DeclarePairedDelimiter",
    "graphicx": r"\includegraphics \rotatebox \scalebox \resizebox \graphicspath",
    "xcolor": r"\textcolor \color \colorbox \fcolorbox \definecolor \pagecolor", "cancel": r"\cancel \bcancel \xcancel",
    "hyperref": r"\href \url \autoref \hypersetup \nolinkurl", "geometry": r"\geometry \newgeometry",
    "caption": r"\captionof \captionsetup", "subcaption": r"\subcaption \subcaptionbox \subcaptionsetup subfigure subtable",
    "booktabs": r"\toprule \midrule \bottomrule \cmidrule", "multirow": r"\multirow", "tabularx": "tabularx",
    "multicol": "multicols multicols*", "enumitem": r"\setlist", "listings": r"\lstset \lstinline lstlisting",
    "tikz": r"\tikz \usetikzlibrary \tikzset tikzpicture", "siunitx": r"\SI \si \qty \unit \num \ang",
    "float": r"\newfloat \floatstyle \restylefloat", "setspace": r"\singlespacing \onehalfspacing \doublespacing \setstretch spacing",
    "fancyhdr": r"\fancyhf \fancyhead \fancyfoot \lhead \chead \rhead \lfoot \cfoot \rfoot", "titlesec": r"\titleformat \titlespacing",
    "colortbl": r"\rowcolor \cellcolor \columncolor", "csquotes": r"\enquote", "wrapfig": "wrapfigure wraptable", "pdfpages": r"\includepdf",
    "gensymb": r"\degree \celsius", "mhchem": r"\ce",
    "chemfig": r"\chemfig \setchemfig \schemestart \schemestop \chemname",
}
DE_QUEM = {c: p for p, cs in PACOTES.items() for c in cs.split()}
OPCOES = {"mhchem": "[version=4]"}
KERNEL = {"cases", "matrix", "pmatrix"}           # sem amsmath dão outro erro, não "undefined"
USEPACKAGE = re.compile(r"^[ \t]*\\usepackage\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}.*$", re.M)


def falta_para(pacote):
    """O que impede usar o pacote ("" se nada). Testa num documento mínimo: o .sty pode existir sem as dependências,
    e perguntar ao kpsewhich do MiKTeX baixaria o pacote sem avisar."""
    with tempfile.TemporaryDirectory() as d:
        pathlib.Path(d, "t.tex").write_text(
            rf"\documentclass{{article}}\usepackage{OPCOES.get(pacote, '')}{{{pacote}}}\begin{{document}}x\end{{document}}", "utf-8")
        try:
            r = subprocess.run([compilador.ferramenta("pdflatex"), "-disable-installer", "-draftmode", "-interaction=nonstopmode", "t.tex"], cwd=d,
                               stdin=subprocess.DEVNULL, capture_output=True, creationflags=SEM_JANELA, timeout=60, env=compilador.ambiente())
        except (OSError, subprocess.TimeoutExpired):
            return pacote
    m = re.search(r"File `(.+?)(?:\.sty)?' not found", r.stdout.decode("utf-8", "replace"))
    return m[1] if m else pacote if r.returncode else ""


def linha_do_pacote(texto):
    """Linha (a partir de 0) onde entra um \\usepackage novo; None se não houver preâmbulo."""
    fim = re.search(r"^[^%\n]*\\begin\{document\}", texto, re.M)
    if not fim:
        return None
    usados = list(USEPACKAGE.finditer(texto, 0, fim.start()))
    hyper = next((m for m in usados if re.search(r"\b(hyperref|cleveref)\b", m[1])), None)
    if hyper:                                     # o hyperref tem de ficar por último
        return texto.count("\n", 0, hyper.start())
    classe = re.search(r"^[^%\n]*\\documentclass\s*(?:\[[^\]]*\])?\s*\{[^}]*\}", texto, re.M)
    ultimo = usados[-1] if usados else classe
    return texto.count("\n", 0, ultimo.end()) + 1 if ultimo and "\n" in texto[ultimo.end():fim.start() + 1] else None


class Api(Projetos):
    def __init__(self, pasta=None):
        self._janela = None
        self._trava = threading.RLock()
        self._pendente = None          # (rel, texto) ainda não gravado
        self._seq = 0                  # o pywebview não garante a ordem das chamadas
        self._lido = {}                # rel -> (mtime_ns, fim de linha)
        self._proc = None
        self._parar = False
        self._gerador = None
        self._compilando = threading.Lock()
        self._ultima = None
        self._principal = None
        self._previa = Previa()
        self._espera = Espera()
        self._indice = {}
        self._lista = None
        self._link_novo = None
        self._impede = {}              # pacote -> o que falta instalar para ele funcionar
        self._dic, self._trava_dic = None, threading.Lock()
        try:
            estado = json.loads(ESTADO.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            estado = {}
        self._recentes = [p for p in estado.get("recentes", []) if os.path.isdir(p)]
        self._fixos = [p for p in estado.get("fixos", []) if os.path.isdir(p)]
        self._preferencias = estado.get("preferencias", {})
        self._sessoes = estado.get("sessoes", {})
        self._principais = estado.get("principais", {})
        self._corretor = estado.get("corretor", True)
        self._automatico = estado.get("automatico", True)
        self._cor, self._tema = 0, "windows"
        self._escolher_aparencia(estado.get("cor"), estado.get("tema"))
        self._raiz = None
        if pasta and os.path.isdir(pasta):
            self._abrir(pasta)

    # ---------- projeto ----------
    def _abrir(self, pasta):
        self.gravar_pendente()
        self._espera.encerrar()
        self._previa.limpar()
        self._indice.clear()
        self._raiz = pathlib.Path(pasta).resolve()
        self._lido, self._principal, self._ultima = {}, None, None
        p = str(self._raiz)
        self._recentes = [p] + [r for r in self._recentes if r != p][:15]
        self._recentes.extend(r for r in self._fixos if r not in self._recentes)
        self._gravar_estado()

    def _gravar_estado(self):
        with self._trava:
            gravar(ESTADO, json.dumps({"recentes": self._recentes, "fixos": self._fixos,
                                      "preferencias": self._preferencias, "sessoes": self._sessoes,
                                      "principais": self._principais, "corretor": self._corretor, "automatico": self._automatico,
                                      "cor": self._cor, "tema": self._tema}))

    def _caminho(self, rel):
        alvo = (self._raiz / rel).resolve()
        if alvo != self._raiz and alvo.is_relative_to(self._raiz):
            return alvo
        raise ValueError("Caminho fora do projeto")

    def _arquivos(self):
        for base, pastas, nomes in os.walk(self._raiz):
            pastas[:] = sorted(d for d in pastas if not d.startswith(".") and d != "__pycache__")
            for n in sorted(nomes, key=str.lower):
                p = pathlib.Path(base, n)
                saida = p.suffix.lower() == ".pdf" and p.with_suffix(".tex").exists() or n == "quimica.tex" and gerado(p)
                if p.suffix.lower() not in OCULTAR and not n.endswith(".folha-tmp") and not saida:
                    yield p

    def projeto(self):
        if not self._raiz:
            return {"nome": None, "arquivos": [], "fixos": self._fixos, "recentes": self._recentes, "modelos": list(MODELOS),
                    "editados": {p: editado(p) for p in self._recentes}}
        self._lista = [p.relative_to(self._raiz).as_posix() for p in self._arquivos()]
        return {"nome": self._raiz.name, "recentes": self._recentes, "modelos": list(MODELOS),
                "sessao": self._sessoes.get(str(self._raiz), {}),
                "pendente": self._recuperavel(),
                "principal": self._principais.get(str(self._raiz), ""),
                "arquivos": self._lista}

    def _escolher(self, tipo, **kw):
        r = self._janela.create_file_dialog(tipo, **kw)
        return (r if isinstance(r, str) else r[0]) if r else None

    def inicio(self):
        """Volta ao seletor sem perder um rascunho nem trocar de projeto durante a compilação."""
        if self._compilando.locked():
            self.parar()
        with self._compilando, self._trava:
            salvo = self.gravar_pendente()
            if "ocupado" in salvo:
                raise ValueError(f"{salvo['ocupado']} está aberto em outro programa")
            if "conflito" in salvo:
                return salvo
            self._raiz = self._principal = self._ultima = None
            self._espera.encerrar()
            self._previa.limpar()
            self._indice.clear()
            self._lido.clear()
            self._recentes = [p for p in self._recentes if os.path.isdir(p)]
            return self.projeto()

    def abrir_pasta(self, pasta=None):
        pasta = pasta or self._escolher(webview.FileDialog.FOLDER)
        if not pasta:
            return None
        if not os.path.isdir(pasta):
            raise ValueError("A pasta não foi encontrada. Use Abrir pasta para localizar o projeto.")
        self._abrir(pasta)
        return self.projeto()

    def _pasta_nova(self, pasta):
        if pasta.exists():
            raise ValueError(f"Já existe uma pasta chamada {pasta.name} nesse lugar")
        pasta.mkdir()

    def novo_projeto(self, nome, modelo):
        onde = self._escolher(webview.FileDialog.FOLDER)
        if not onde:
            return None
        pasta = pathlib.Path(onde, re.sub(r'[<>:"/\\|?*]', "-", nome).strip(" .") or "projeto")
        self._pasta_nova(pasta)
        gravar(pasta / "main.tex", MODELOS[modelo])
        self._abrir(pasta)
        return self.projeto()

    def importar_zip(self):
        arquivo = self._escolher(webview.FileDialog.OPEN, file_types=("Zip (*.zip)",))
        onde = arquivo and self._escolher(webview.FileDialog.FOLDER)
        if not onde:
            return None
        pasta = pathlib.Path(onde, pathlib.Path(arquivo).stem)
        self._pasta_nova(pasta)
        try:
            extrair_zip(arquivo, pasta)
        except Exception as e:                      # não deixa meia pasta impedindo tentar de novo
            shutil.rmtree(pasta, ignore_errors=True)
            if isinstance(e, zipfile.BadZipFile):
                raise ValueError("Este arquivo não é um .zip válido") from e
            raise
        self._abrir(pasta)
        return self.projeto()

    # ---------- arquivos ----------
    def ler(self, rel):
        self.gravar_pendente()
        p = self._caminho(rel)
        if p.suffix.lower() in IMAGEM:
            tipo = mimetypes.guess_type(p.name)[0]
            return {"imagem": f"data:{tipo};base64,{base64.b64encode(p.read_bytes()).decode()}"}
        if p.suffix.lower() not in TEXTO:
            return {"erro": "Este tipo de arquivo não abre no editor."}
        try:
            texto = ler_texto(p)
        except UnicodeDecodeError:
            return {"erro": "Arquivo não está em UTF-8. Não abri para não estragar os acentos."}
        self._lido[rel] = (p.stat().st_mtime_ns, "\r\n" if "\r\n" in texto else "\n")
        r = {"texto": texto.replace("\r\n", "\n")}
        copia = self._rascunho(rel)
        if copia.is_file() and not self._pendente:
            anterior = copia.read_text('utf8')
            if anterior != r["texto"]:
                r["recuperar"] = anterior
            else:
                self._remover_rascunho(rel)
        return r

    def tratar_rascunho(self, rel, manter):
        with self._trava:
            copia = self._rascunho(rel)
            if copia.is_file():
                self._guardar_versao(rel, ler_texto(self._caminho(rel) if manter else copia), True)
                if not manter:
                    self._remover_rascunho(rel)

    def mudou_fora(self, rel):
        with self._trava:
            p = self._caminho(rel)
            return rel in self._lido and p.exists() and p.stat().st_mtime_ns != self._lido[rel][0]

    def rascunho(self, rel, texto, seq):
        with self._trava:
            if seq > self._seq:
                self._seq, self._pendente = seq, (rel, texto)
                if not self._espera.pronta() and not self._compilando.locked():
                    self._adiantar(rel)
                try:
                    copia = self._rascunho(rel)
                    copia.parent.mkdir(exist_ok=True, parents=True)
                    gravar(copia, texto)
                except OSError:
                    return False  # ainda é possível salvar o próprio documento
                return True

    def _adiantar(self, rel, exato=False):
        principal = self._principal or self._achar_principal(rel)
        if principal:
            threading.Thread(target=self._espera.preparar, args=(principal.resolve(), self._raiz, 1.5, exato), daemon=True).start()

    def gravar_pendente(self, forcar=False):
        with self._trava:
            if not self._pendente:
                return {"ok": True}
            rel, texto = self._pendente
            p = self._caminho(rel)
            mtime, fim = self._lido.get(rel, (None, "\n"))
            if not forcar and p.exists() and p.stat().st_mtime_ns != mtime:
                return {"conflito": rel}
            novo = texto.replace("\n", fim)
            if p.exists():
                antigo = ler_texto(p)
                if antigo != novo:
                    self._guardar_versao(rel, antigo, forcar)
            p.parent.mkdir(parents=True, exist_ok=True)
            try:
                gravar(p, novo)
            except PermissionError:
                if self._compilando.locked():       # o LaTeX está lendo o arquivo; o rascunho continua pendente
                    return {"ocupado": rel}
                raise ValueError(f"{rel} está aberto em outro programa") from None
            self._lido[rel] = (p.stat().st_mtime_ns, fim)
            self._pendente = None
            self._remover_rascunho(rel)
            if not self._compilando.locked():
                self._adiantar(rel)                     # o preâmbulo pode ter mudado
            return {"ok": True}

    def descartar(self):
        with self._trava:
            if self._pendente:
                self._guardar_versao(*self._pendente, True)
                self._remover_rascunho(self._pendente[0])
            self._pendente = None

    def criar(self, rel):
        p = self._caminho(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            raise ValueError(f"Já existe: {rel}")
        # O primeiro .tex do projeto é um documento completo; os outros são partes dele e nascem vazios.
        gravar(p, MODELOS["Em branco"] if p.suffix == ".tex" and not self._achar_principal(None) else "")
        return self.projeto()

    def renomear(self, rel, novo):
        self.gravar_pendente()
        destino = self._caminho(novo)
        if destino.exists() and not destino.samefile(self._caminho(rel)):     # samefile: só mudou maiúscula
            raise ValueError("Já existe um arquivo com esse nome")
        destino.parent.mkdir(parents=True, exist_ok=True)
        self._caminho(rel).rename(destino.with_name(pathlib.Path(novo).name))
        if self._principais.get(str(self._raiz)) == rel:
            self._principais[str(self._raiz)] = novo
            self._gravar_estado()
        self._lido.pop(rel, None)
        return self.projeto()

    def apagar(self, rel):
        self.gravar_pendente()
        destino = self._raiz / ".historico" / "lixeira" / f"{time.strftime('%Y%m%d-%H%M%S')}-{pathlib.Path(rel).name}"
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(self._caminho(rel), destino)
        if self._principais.get(str(self._raiz)) == rel:
            self._principais.pop(str(self._raiz))
            self._gravar_estado()
        self._lido.pop(rel, None)
        return self.projeto()

    def adicionar(self):
        r = self._janela.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True)
        pares = [(origem, self._raiz / os.path.basename(origem)) for origem in r or []]
        for _, destino in pares:                    # confere todos antes de copiar o primeiro
            if destino.exists():
                raise ValueError(f"Já existe: {destino.name}")
        for origem, destino in pares:
            shutil.copy2(origem, destino)
        return self.projeto()

    def colar_imagem(self, dados, tipo, ativo):
        """Grava a imagem em imagens/, ao lado do arquivo principal, e devolve o caminho que o LaTeX usa."""
        ext = {"image/png": ".png", "image/jpeg": ".jpg"}.get(tipo)
        if not ext:
            raise ValueError("Só dá para colar imagem PNG ou JPG")
        principal = self._achar_principal(ativo)
        pasta = (principal.parent if principal else self._raiz) / "imagens"
        pasta.mkdir(exist_ok=True)
        n = 1
        while any((pasta / f"figura-{n}{e}").exists() for e in (".png", ".jpg")):
            n += 1
        with open(pasta / f"figura-{n}{ext}", "xb") as f:
            f.write(base64.b64decode(dados))
        return f"imagens/figura-{n}{ext}"

    # ---------- histórico ----------
    def _pasta_versoes(self, rel):
        self._caminho(rel)
        return self._caminho(pathlib.Path(".historico") / self._caminho(rel).relative_to(self._raiz))

    def _guardar_versao(self, rel, texto, sempre):
        versoes.guardar(self._pasta_versoes(rel), texto, sempre)

    def historico(self, rel):
        return versoes.listar(self._pasta_versoes(rel))

    def versao(self, rel, quando):
        return versoes.ler(self._pasta_versoes(rel), quando).replace("\r\n", "\n")

    # ---------- compilar ----------
    def _rodar(self, args, pasta, limite=180):
        env = compilador.ambiente()
        args = [compilador.ferramenta(args[0]), *args[1:]]
        self._proc = subprocess.Popen(args, cwd=pasta, env=env, stdin=subprocess.DEVNULL,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=SEM_JANELA)
        try:
            saida = self._proc.communicate(timeout=limite)[0]
        except subprocess.TimeoutExpired:
            self.parar()
            saida = self._proc.communicate()[0] + b"\n! Tempo esgotado.\n"
        return self._proc.returncode, saida.decode("utf-8", "replace")

    def _quimica(self):
        if self._gerador is None:
            from quimica.gera import Gerador
            self._gerador=Gerador(ESTADO.with_name("folha-quimica.json"))
        return self._gerador

    def _acompanhar(self, proc):
        self._proc = proc                               # o botão Parar também alcança a passada adiantada

    def parar(self):
        self._parar = True
        if self._gerador is not None:
            self._gerador.motor.fechar()
        if self._proc and self._proc.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self._proc.pid)],
                           capture_output=True, creationflags=SEM_JANELA)

    def _achar_principal(self, ativo):
        escolha = self._principais.get(str(self._raiz))
        if escolha:
            p = self._caminho(escolha)
            if p.is_file():
                return p
        candidatos = [self._caminho(ativo)] if ativo and ativo.endswith(".tex") else []
        candidatos.append(self._raiz / "main.tex")
        for p in itertools.chain(candidatos, (p for p in self._arquivos() if p.suffix == ".tex")):
            if p.is_file() and p.resolve().is_relative_to(self._raiz) and re.search(r"^[^%\n]*\\documentclass", p.read_text("utf-8", "replace"), re.M):
                return p

    def _escolher_aparencia(self, cor, tema):
        if cor in range(7):                         # 0 é a cor original; 1 a 6 são as famílias de app.css
            self._cor = int(cor)
        if tema in ("windows", "claro", "escuro"):
            self._tema = tema

    def barra_titulo(self, fundo, texto):
        """Usa as cores sRGB da interface na moldura nativa do QuimTex."""
        if not self._janela or not self._janela.native:
            return
        if not all(type(c) is int and 0 <= c <= 0xffffff for c in (fundo, texto)):
            return
        import ctypes
        from ctypes import wintypes
        hwnd = wintypes.HWND(self._janela.native.Handle.ToInt64())
        definir = ctypes.windll.dwmapi.DwmSetWindowAttribute
        # COLORREF já vem no formato 0x00BBGGRR. Sistemas antigos ignoram
        # os atributos de cor e usam apenas o modo claro ou escuro.
        escuro = int((fundo >> 8 & 255) < 128)
        for atributo, valor in ((20, escuro), (35, fundo), (36, texto)):
            dado = wintypes.DWORD(valor)
            definir(hwnd, atributo, ctypes.byref(dado), ctypes.sizeof(dado))

    def aparencia(self, cor=None, tema=None):
        if cor is not None or tema is not None:
            self._escolher_aparencia(cor, tema)
            self._gravar_estado()
        return {"cor": self._cor, "tema": self._tema}

    def automatico(self, ligar=None):
        if ligar is not None:
            self._automatico = bool(ligar)
            self._gravar_estado()
        return self._automatico

    def compilar(self, ativo, capitulo=None, rapido=False):
        with self._compilando:
            try:
                if capitulo:
                    inicio = time.monotonic()
                    self._parar = False
                    salvo = self.gravar_pendente()
                    if not salvo.get("ok"):
                        return salvo
                    r = self._capitulo(ativo, capitulo, erros_do_log)
                    r["segundos"] = round(time.monotonic()-inicio, 2)
                    return r
                return self._compilar(ativo, rapido)
            except Exception as erro:
                if self._parar:
                    return {"erros": [], "log": "", "parado": True}
                msg = f"Falha na compilação: {erro}"
                return {"erros": [{"arquivo": "", "linha": 0, "tipo": "erro", "dica": "", "msg": msg}], "log": msg}

    def _compilar(self, ativo, rapido=False):
        salvo = self.gravar_pendente()
        if "ocupado" in salvo:
            raise ValueError(f"{salvo['ocupado']} está aberto em outro programa")
        if "conflito" in salvo:
            return salvo
        self._parar = False
        raiz = self._raiz
        principal = self._achar_principal(ativo)
        if not principal or not principal.resolve().is_relative_to(raiz):
            raise ValueError(r"Nenhum arquivo .tex com \documentclass neste projeto.")
        self._principal = principal
        inicio = time.monotonic()
        textos, usos, inclui = fontes(principal, raiz, self._indice)
        problemas = self._quimica().preparar(principal, usos, inclui) if usos or inclui else []
        if self._parar or raiz != self._raiz:
            return {"erros": [], "log": "", "parado": True}
        extra = "".join(f"{u.arquivo.as_posix()}:{u.linha}: {msg}\n" for u, msg in problemas)
        reutilizado = False
        if self._ultima and self._ultima[0] == principal:
            _, arquivos, log, motor = self._ultima
            reutilizado = all(compilador.data(p) == t for p, t in arquivos.items())
        if reutilizado:
            ok = True
        else:
            self._ultima = None
            antes = time.time_ns()
            log, ok, motor = compilador.compilar(principal, textos, self._rodar, lambda: self._parar,
                                                 lambda: self._espera.usar(principal, raiz, textos, self._acompanhar), rapido)
            if ok and motor != "parcial" and raiz == self._raiz and not self._parar:
                arquivos = compilador.dependencias(principal, raiz, antes, textos)
                if arquivos:
                    self._ultima = principal, arquivos, log, motor
        if self._parar or raiz != self._raiz:
            return {"erros": [], "log": "", "parado": True}
        erros = erros_do_log(extra + log, principal.parent, raiz)
        if not ok and not any(e["tipo"] == "erro" for e in erros):
            erros.append(dict(arquivo="", linha=0, tipo="erro", dica="", msg="Compilação incompleta. Consulte o log."))
        r = {"erros": erros, "log": extra + log, "parado": False, "motor": motor, "reutilizado": reutilizado,
             "principal": principal.relative_to(raiz).as_posix(),
             "faltam": self._pacotes_que_faltam(erros, textos)}
        if not reutilizado:
            lista = [p.relative_to(raiz).as_posix() for p in self._arquivos()]
            if lista != self._lista:
                r["arquivos"] = lista
                self._lista = lista
        if ok:
            r["pdf"] = self._previa.publicar(principal.with_suffix(".pdf"), raiz)
            if not reutilizado:
                self._adiantar(ativo, True)                   # a próxima edição já encontra um processo pronto
        r["segundos"] = round(time.monotonic() - inicio, 2)
        return r

    def _pacotes_que_faltam(self, erros, textos):
        """Linhas a pôr no preâmbulo. Só age sobre o que o LaTeX não reconheceu; explica quando o pacote não está instalado."""
        limpo = re.sub(r"(?<!\\)%.*", "", textos)
        usados = {n.strip() for m in re.findall(r"\\usepackage\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}", limpo) for n in m.split(",")}
        faltam = []
        nomes = [(e, m[1]) for e in erros if (m := re.match(r"(?:Comando|Ambiente) desconhecido: (\S+)", e["dica"]))]
        if any(e["tipo"] == "erro" for e in erros):
            nomes += [(None, n) for n in KERNEL if f"\\begin{{{n}}}" in limpo]
        for erro, nome in nomes:
            if nome.lstrip("\\") in COMANDOS:
                if not re.search(r"\\input\s*(?:\{\s*|\s+)quimica(?:\.tex)?(?:\s*\}|\s|$)", limpo):
                    if nome == r"\quimica" and "chemfig" not in usados:
                        faltam.append(r"\usepackage{chemfig}")
                    faltam.append(r"\input{quimica}")
                continue
            pacote = DE_QUEM.get(nome)
            if not pacote or pacote in usados:
                continue
            if self._impede.get(pacote, "?"):       # guarda só o que deu certo: o resto pode ser instalado depois
                self._impede[pacote] = falta_para(pacote)
            impede = self._impede[pacote]
            if not impede:
                faltam.append(rf"\usepackage{OPCOES.get(pacote, '')}{{{pacote}}}")
            elif erro:
                erro["dica"] = f"{nome} precisa do pacote {pacote}, " + (
                    "que não está instalado" if impede == pacote else f"mas falta instalar {impede}")
        return sorted(set(faltam), key=lambda l: (l.startswith(r"\input"), "hyperref" in l, faltam.index(l)))

    def lugar_do_pacote(self, texto):
        return linha_do_pacote(texto)

    def adicionar_pacotes(self, rel, linhas):
        """Para quando o arquivo principal não é o que está aberto no editor."""
        with self._trava:
            p = self._caminho(rel)
            antigo = ler_texto(p)
            fim = "\r\n" if "\r\n" in antigo else "\n"
            texto = antigo.replace("\r\n", "\n")
            onde = linha_do_pacote(texto)
            if onde is None:
                return False
            partes = texto.split("\n")
            self._guardar_versao(rel, antigo, True)
            gravar(p, "\n".join(partes[:onde] + linhas + partes[onde:]).replace("\n", fim))
            self._lido.pop(rel, None)
            return True

    def _pdf(self):
        p = self._principal or (self._raiz and self._achar_principal(None))
        if p and p.with_suffix(".pdf").exists():
            self._principal = p
            return p.with_suffix(".pdf")

    def pdf_atual(self):
        p = self._pdf()
        return self._previa.publicar(p, self._raiz) if p else None

    def confirmar_pdf(self, url):
        self._previa.confirmar(url)

    def salvar_pdf(self, url=None):
        destino = self._escolher(webview.FileDialog.SAVE, directory=str(self._raiz),
                                 save_filename=self._raiz.name + ".pdf", file_types=("PDF (*.pdf)",))
        if not destino:
            return False
        if pathlib.Path(destino).suffix.lower() != ".pdf":
            raise ValueError("Escolha um arquivo .pdf.")
        try:
            self._previa.exportar(url, pathlib.Path(destino))
        except PermissionError:
            raise ValueError("Feche o PDF de destino e tente novamente.") from None
        return True

    def desenho(self, ativo, trecho):
        """PDF (base64) só com o trecho, no tamanho dele e com o preâmbulo do projeto. A tela o converte em PNG."""
        principal = self._achar_principal(ativo)
        if not principal:
            raise ValueError(r"Nenhum arquivo .tex com \documentclass neste projeto.")
        preambulo = re.split(r"(?m)^[^%\n]*\\begin\{document\}", ler_texto(principal), maxsplit=1)[0]
        corpo = re.split(r"(?m)^[^%\n]*\\begin\{document\}", ler_texto(self._caminho(ativo)), maxsplit=1)[-1]
        # o desenho pode usar um comando definido no meio do texto
        extras = [l for l in re.findall(r"(?m)^\s*\\(?:(?:re|provide)?(?:new)?command|definecolor|setchemfig)\b.*", corpo) if l.count("{") == l.count("}")]
        with self._compilando, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            pasta = pathlib.Path(d).resolve()
            tex = pasta / "desenho.tex"
            tex.write_text("\n".join([preambulo, r"\begin{document}\ifdefined\folhafolga\def\folhafolga{0pt}\fi", *extras, r"\setbox0\hbox{\begingroup " + trecho + r"\endgroup}", r"""\hoffset0pt \voffset0pt \pdfhorigin0pt \pdfvorigin0pt
\pdfpagewidth\dimexpr\wd0+4pt\relax \pdfpageheight\dimexpr\ht0+\dp0+4pt\relax
\shipout\vbox{\kern2pt\hbox{\kern2pt\box0}}
\end{document}
"""]), "utf-8")
            _, usos, inclui = fontes(tex, pasta)
            if problemas := self._quimica().preparar(tex, usos, inclui):
                raise ValueError(problemas[0][1])
            for _ in range(1 + bool(re.search(r"\\(?:mecanismo|chemmove)\b", trecho))):      # as setas curvas só acham o lugar na segunda passada
                r = subprocess.run([compilador.ferramenta("pdflatex"), *compilador.OPCOES, "-include-directory=" + str(principal.parent), tex.name],
                                   cwd=pasta, stdin=subprocess.DEVNULL, capture_output=True, creationflags=SEM_JANELA, timeout=90, env=compilador.ambiente())
            erros = [e for e in erros_do_log(r.stdout.decode("utf-8", "replace"), pasta, pasta) if e["tipo"] == "erro"]
            if erros or r.returncode:
                raise ValueError("Não consegui desenhar: " + (erros[0]["dica"] or erros[0]["msg"] if erros else "confira o comando."))
            return base64.b64encode(tex.with_suffix(".pdf").read_bytes()).decode()

    def salvar_imagem(self, dados, dpi, nome):
        nome = re.sub(r"\W+", "-", nome).strip("-")[:60] or "estrutura"
        destino = self._escolher(webview.FileDialog.SAVE, directory=str(self._raiz), save_filename=nome + ".png", file_types=("Imagem PNG (*.png)",))
        if not destino:
            return False
        destino = pathlib.Path(destino)
        if destino.suffix.lower() != ".png":
            raise ValueError("Escolha um arquivo .png.")
        png = base64.b64decode(dados)
        # A tela não grava a resolução; sem ela o Word abriria a imagem seis vezes maior. Entra logo após o IHDR.
        medida = b"pHYs" + struct.pack(">IIB", round(dpi / .0254), round(dpi / .0254), 1)
        destino.write_bytes(png[:33] + struct.pack(">I", 9) + medida + struct.pack(">I", zlib.crc32(medida)) + png[33:])
        return True

    # ---------- SyncTeX ----------
    def _synctex(self, args):
        saida = subprocess.run([compilador.ferramenta("synctex"), *args], cwd=self._principal.parent, capture_output=True,
                               creationflags=SEM_JANELA, timeout=20, env=compilador.ambiente()).stdout.decode("utf-8", "replace")
        d = {}
        for linha in saida.splitlines():
            chave, _, valor = linha.partition(":")
            d.setdefault(chave, valor)                  # só o primeiro resultado
        return d

    def ir_para_pdf(self, rel, linha):
        pdf = self._pdf()
        if not pdf:
            return None
        alvo = os.path.relpath(self._caminho(rel), pdf.parent).replace("\\", "/")
        for nome in (f"./{alvo}", alvo, str(self._caminho(rel))):
            d = self._synctex(["view", "-i", f"{linha}:0:{nome}", "-o", pdf.name])
            if "Page" in d:
                return {"pagina": int(d["Page"]), "x": float(d["h"]), "y": float(d["v"]),
                        "w": float(d["W"]), "h": float(d["H"])}

    def ir_para_codigo(self, pagina, x, y):
        pdf = self._pdf()
        if not pdf:
            return None
        d = self._synctex(["edit", "-o", f"{pagina}:{x:.2f}:{y:.2f}:{pdf.name}"])
        if "Input" in d:
            alvo = (pdf.parent / d["Input"].strip()).resolve()
            if alvo.is_relative_to(self._raiz):
                return {"arquivo": alvo.relative_to(self._raiz).as_posix(), "linha": int(d["Line"])}

    # ---------- ortografia ----------
    def _dicionario(self):
        with self._trava_dic:                       # carrega uma vez só, no primeiro uso
            if not self._dic:
                self._dic = ortografia.Dicionario(ESTADO.with_name("folha-palavras.txt"))
            return self._dic

    def corretor(self, ligar=None):
        if ligar is not None:
            self._corretor = bool(ligar)
            self._gravar_estado()
        return self._corretor

    def erradas(self, palavras):
        d = self._dicionario()
        return [p for p in palavras if not d.conhece(p)]

    def sugestoes(self, palavra):
        return self._dicionario().sugestoes(palavra)

    def aprender(self, palavra):
        self._dicionario().aprender(palavra)

    def molecula(self, nome):
        from quimica.estrutural import geometria, COMUNS
        from quimica.propriedades import propriedades
        if not nome or len(nome)>180 or not self._compilando.acquire(blocking=False):
            return None
        try:
            smiles = COMUNS.get(nome) or self._quimica().motor.resolver([nome]).get(nome)
            if not smiles:
                return None
            pontos, ligacoes = geometria(smiles)
            info = propriedades(smiles)
            return {"pontos":pontos, "ligacoes":ligacoes, "formula":info["formula"][4:-1],
                    "massa":info["massa"].replace("~"," ")}
        except (ValueError, RuntimeError):
            return None
        finally:
            self._compilando.release()

    def elementos(self):
        from quimica.propriedades import massa_atomica, NOMES
        return {s: [nome.capitalize(), z, round(massa_atomica(s), 4)] for z, (s, nome) in enumerate(NOMES.items(), 1)}

    def iniciar_editor(self):
        return dict(projeto=self.projeto(),aparencia=self.aparencia(),automatico=self.automatico(),
                    corretor=self.corretor(),preferencias=self.preferencias(),nomes=self.nomes_quimicos())

    def versao_nova(self):
        achada = atualizacao.nova()
        self._link_novo = achada and achada["link"]
        return achada and achada["versao"]

    def baixar_versao(self):
        if self._link_novo:
            webbrowser.open(self._link_novo)

    def indice_cientifico(self,ativo,texto):
        from ciencia import indexar
        if not self._raiz or not ativo:return None
        raiz=self._raiz
        p=self._achar_principal(ativo) or self._caminho(ativo)
        return indexar(raiz,p,self._lista or [],ativo,texto)

    def conferir_reacao(self,expressoes):
        from ciencia import conferir
        itens=[]
        for s in expressoes[:80]:
            try:itens.append(dict(etapas=conferir(s)))
            except ValueError as e:itens.append(dict(erro=str(e)))
        return itens

    def capa_projeto(self,pasta,imagem=None):
        """Apenas a primeira página do PDF principal dos projetos conhecidos."""
        if pasta not in self._recentes:return
        raiz=pathlib.Path(pasta).resolve()
        if imagem is not None and self._raiz==raiz:
            pdf=self._pdf()
        else:
            p=raiz/self._principais.get(pasta,'main.tex')
            if not p.is_file():
                p=next((f for f in raiz.glob('*.tex') if f.with_suffix('.pdf').is_file()),None)
            pdf=p.with_suffix('.pdf') if p else None
        if not pdf or not pdf.is_file() or not pdf.resolve().is_relative_to(raiz):return
        info=pdf.stat()
        meta=f'{pdf}|{info.st_mtime_ns}|{info.st_size}'
        nome=hashlib.sha256(pasta.encode()).hexdigest()
        cache=ESTADO.parent/'QuimTex-capas'/(nome+'.json')
        if imagem is not None:
            if imagem.startswith('data:image/jpeg;base64,') and len(imagem)<140000:
                cache.parent.mkdir(exist_ok=True)
                gravar(cache,json.dumps([meta,imagem]))
            return
        if cache.is_file():
            try:
                chave,img=json.loads(cache.read_text('utf8'))
                if chave==meta and img.startswith('data:image/jpeg;base64,'):return dict(img=img)
            except (OSError,ValueError,TypeError,AttributeError):pass
        if info.st_size<=6*1024**2:
            return dict(pdf=base64.b64encode(pdf.read_bytes()).decode())

    def nomes_quimicos(self):
        return sorted(set(EXIBIR.values()))


def tema_claro(tema):
    if tema != "windows":
        return tema == "claro"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return bool(winreg.QueryValueEx(k, "AppsUseLightTheme")[0])
    except OSError:
        return True


def main():
    # Agrupa as janelas do editor separadamente de outros aplicativos Python.
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("QuimTex.Editor")
    mimetypes.add_type("text/javascript", ".mjs")
    mimetypes.add_type("text/javascript", ".js")
    api = Api(sys.argv[1] if len(sys.argv) > 1 else None)
    porta = os.environ.get("QUIMTEX_DEBUG") or os.environ.get("FOLHA_DEBUG")
    if porta:
        webview.settings["REMOTE_DEBUGGING_PORT"] = int(porta)
    os.chdir(AQUI)
    claro = tema_claro(api._tema)
    api._janela = webview.create_window("QuimTex", site(api), js_api=api, width=1360, height=800,
                                        min_size=(900, 500), maximized=True, background_color="#ffffff" if claro else "#171b22")

    def antes_de_mostrar():
        # Evita a barra branca enquanto o WebView ainda carrega os estilos.
        api.barra_titulo(0xffffff if claro else 0x221b17, 0x1f1814 if claro else 0xf4efec)

    api._janela.events.before_show += antes_de_mostrar

    def fechando():
        api.parar()
        api._espera.encerrar()
        for _ in range(4):                          # o LaTeX interrompido ainda pode segurar o arquivo por um instante
            try:
                salvo = api.gravar_pendente()
            except (OSError, ValueError):
                salvo = {"ocupado": True}
            if "ocupado" not in salvo:
                break
            time.sleep(.1)
        if "ok" not in salvo:                       # mudou por fora ou continua preso: guarda no histórico
            rel, texto = api._pendente
            api._guardar_versao(rel, texto, True)

    api._janela.events.closing += fechando
    try:
        webview.start(http_server=True, icon=str(AQUI / "web" / "QuimTex.ico"))
    finally:
        api._previa.limpar()


if __name__ == "__main__":
    main()
