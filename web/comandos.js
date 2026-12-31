// O que o autocompletar oferece. {} vazio recebe o cursor; ¦ marca o lugar dele quando não é o primeiro {}.
export const COMANDOS = (
  'begin{} end{} section{} subsection{} subsubsection{} chapter{} part{} paragraph{} section*{} subsection*{} ' +
  'textbf{} textit{} underline{} emph{} texttt{} textsc{} textrm{} textsf{} textcolor{}{} text{} ' +
  'item label{} ref{} eqref{} pageref{} autoref{} cite{} footnote{} caption{} href{}{} url{} ' +
  'includegraphics{} includegraphics[width=0.8\\linewidth]{} input{} include{} usepackage{} usepackage[]{} documentclass{} ' +
  'title{} author{} date{} today maketitle tableofcontents listoffigures listoftables appendix bibliography{} bibliographystyle{} ' +
  'quimica{} quimica{}[] quimica[0.5\\linewidth]{} estrutura{} newman{} fischer{} cadeira{} distribuicao{} formula{} massa{} iupac{} funcao{} condensada{} percentual{} lewis{} balancear{} reacao{} mecanismo{} ce{} chemfig{} chemname{}{} schemestart schemestop arrow setchemfig{} ' +
  'frac{}{} dfrac{}{} tfrac{}{} sqrt{} sqrt[]{} sum sum_{}^{} int int_{}^{} iint oint prod prod_{}^{} lim lim_{} binom{}{} ' +
  'vec{} hat{} bar{} dot{} ddot{} tilde{} overline{} overrightarrow{} underbrace{}_{} overbrace{}^{} boxed{} cancel{} ' +
  'mathrm{} mathbf{} mathbb{} mathcal{} mathit{} operatorname{} left( left[ left\\{ left| right) right] right\\} right| ' +
  'sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh log ln exp max min det gcd ' +
  'alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi pi rho sigma tau upsilon phi varphi chi psi omega ' +
  'Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega ' +
  'cdot times div pm mp ast circ bullet leq geq neq approx equiv sim simeq cong propto ll gg infty partial nabla angle triangle perp parallel degree ' +
  'in notin subset subseteq supset cup cap emptyset forall exists neg wedge vee therefore because ' +
  'to rightarrow leftarrow leftrightarrow Rightarrow Leftarrow Leftrightarrow implies iff mapsto uparrow downarrow rightleftharpoons longrightarrow xrightarrow{} ' +
  'ldots cdots vdots ddots quad qquad hspace{} vspace{} hfill vfill noindent indent par bigskip medskip smallskip newline newpage clearpage pagebreak linebreak ' +
  'centering raggedright raggedleft tiny scriptsize footnotesize small normalsize large Large LARGE huge Huge bfseries itshape ' +
  'hline cline{} multicolumn{}{}{} multirow{}{}{} toprule midrule bottomrule linewidth textwidth columnwidth rule{}{} ' +
  'newcommand{}{} renewcommand{}{} newenvironment{}{}{} newtheorem{}{} setlength{}{} setcounter{}{} geometry{} color{} colorbox{}{} fbox{} mbox{} parbox{}{} verb LaTeX TeX'
).split(' ');

// nome -> [argumentos, miolo]
const FIGURA = '\\centering\n\\includegraphics[width=0.8\\linewidth]{}\n\\caption{}\n\\label{fig:}';
const TABELA = '\\centering\n\\begin{tabular}{}\n  \n\\end{tabular}\n\\caption{}\n\\label{tab:}';
export const AMBIENTES = {
  itemize: ['', '\\item ¦'], enumerate: ['', '\\item ¦'], description: ['', '\\item[¦] '],
  equation: ['', '¦'], 'equation*': ['', '¦'], align: ['', '¦'], 'align*': ['', '¦'], gather: ['', '¦'], 'gather*': ['', '¦'],
  figure: ['[htbp]', FIGURA], table: ['[htbp]', TABELA], tabular: ['{}', ''], tabularx: ['{\\linewidth}{¦}', ''],
  center: ['', '¦'], flushleft: ['', '¦'], flushright: ['', '¦'], abstract: ['', '¦'], quote: ['', '¦'], quotation: ['', '¦'],
  minipage: ['{0.45\\linewidth}', '¦'], multicols: ['{2}', '¦'], verbatim: ['', '¦'], lstlisting: ['', '¦'], document: ['', '¦'],
  cases: ['', '¦'], matrix: ['', '¦'], pmatrix: ['', '¦'], bmatrix: ['', '¦'], vmatrix: ['', '¦'], array: ['{}', ''], split: ['', '¦'], aligned: ['', '¦'], multline: ['', '¦'],
  theorem: ['', '¦'], proof: ['', '¦'], tikzpicture: ['', '¦'], thebibliography: ['{99}', '\\bibitem{}'], titlepage: ['', '¦'], frame: ['{}', ''],
};

export function bloco(nome, recuo = '') {
  const [args, miolo] = AMBIENTES[nome] ?? ['', '¦'], dentro = nome === 'document' ? '' : '  ';
  return `\\begin{${nome}}${args}\n${miolo.split('\n').map(l => dentro + l).join('\n')}\n\\end{${nome}}`.replaceAll('\n', '\n' + recuo);
}

// Separa o texto a inserir da posição do cursor.
export function cursorEm(modelo) {
  let i = modelo.indexOf('¦');
  if (i >= 0) return [modelo.replace('¦', ''), i];
  i = modelo.search(/\{\}|\[\]/);
  return [modelo, i < 0 ? modelo.length : i + 1];
}
