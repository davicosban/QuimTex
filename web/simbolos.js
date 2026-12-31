// Um único catálogo para a faixa de acesso rápido e o painel completo.
// O último campo, se houver, é o desenho em miniaturas/ (feito por miniaturas.py).
// ¦ recebe a seleção ou o cursor. § recebe a base de um expoente ou índice.
const grupos = [
  ['Estruturas', [
    ['Estrutura', 'Desenhar molécula', '\\quimica{¦}', null, true, 'estrutura'],
    ['H–C≡C–H', 'Estrutura com todos os átomos, pelo nome', '\\estrutura{¦}', null, true, 'completa'],
    ['R–C–R', 'Bastão com ramificações R', '\\quimica{R-C(-R)-R¦}', null, true, 'bastao'],
    ['Anel–R', 'Anel com grupos: posição, ligação e grupo', '\\quimica{benzeno(1-R)(4-OH)¦}', null, true, 'anel'],
    ['Texto embaixo', 'Molécula com um texto embaixo', '\\quimica{¦}[]', null, true, 'texto'],
    ['Lewis', 'Estrutura de Lewis', '\\lewis{¦}', null, true, 'lewis'],
  ]],
  ['Reações e mecanismos', [
    ['Reação', 'Reação com estruturas desenhadas', '\\reacao{¦}', null, true, 'reacao'],
    ['Sₙ2', 'Mecanismo de substituição Sₙ2, com setas curvas', '\\mecanismo{HO^-@1 + H3C!1-@2Br!2 -> HO-CH3 + Br^-¦}', null, true, 'sn2'],
    ['E2', 'Mecanismo de eliminação E2', '\\mecanismo{HO^-@1 + H!1-@2CH2-!2CH2-@3Br!3 -> H2O + CH2=CH2 + Br^-¦}', null, true, 'e2'],
    ['C=C + HX', 'Mecanismo de adição de HX a alceno', '\\mecanismo{CH2=@1CH2 + H!1-@2Br!2 -> CH3-CH2^+!3 + Br^-@3 -> CH3-CH2-Br¦}', null, true, 'adicao'],
    ['Nu + C=O', 'Mecanismo de adição nucleofílica à carbonila', '\\mecanismo{HO^-@1 + R-C!1(=@2O!2)-H -> R-C(-O^-)(-OH)-H¦}', null, true, 'carbonila'],
  ]],
  ['Projeções', [
    ['Newman', 'Projeção de Newman: frente / trás / ângulo', '\\newman{CH3 H H / CH3 H H / anti¦}', null, true, 'newman'],
    ['Fischer', 'Projeção de Fischer, de cima para baixo', '\\fischer{CHO, H-OH, HO-H, H-OH, H-OH, CH2OH¦}', null, true, 'fischer'],
    ['Cadeira', 'Ciclo-hexano em cadeira, com grupos em ax ou eq', '\\cadeira{1-OH eq, 4-CH3 ax¦}', null, true, 'cadeira'],
  ]],
  ['Dados do composto', [
    ['Fórmula', 'Fórmula pelo nome', '\\formula{¦}', null, true],
    ['Massa', 'Massa molar', '\\massa{¦}', null, true],
    ['% massa', 'Composição percentual em massa', '\\percentual{¦}', null, true],
    ['Condensada', 'Fórmula condensada', '\\condensada{¦}', null, true],
    ['IUPAC', 'Nome sistemático', '\\iupac{¦}', null, true],
    ['Função', 'Função orgânica', '\\funcao{¦}', null, true],
    ['1s² 2s²', 'Distribuição eletrônica: ferro, Fe ou Fe^2+', '\\distribuicao{¦}', null, true],
    ['Balancear', 'Balancear equação', '\\balancear{¦}', null, true],
  ]],
  ['Fórmulas químicas', [
    ['H₂O', 'Fórmula ou reação', '\\ce{¦}', null, true],
    ['Na⁺', 'Cátion', '\\ce{¦^+}', '^+', true],
    ['Cl⁻', 'Ânion', '\\ce{¦^-}', '^-', true],
    ['¹⁴C', 'Isótopo', '\\ce{^{14}_{6}C}', '^{14}_{6}C', true],
    ['e⁻', 'Elétron', '\\ce{e^-}', 'e^-', true],
    ['(s)', 'Sólido', '\\ce{¦(s)}', '(s)', true],
    ['(l)', 'Líquido', '\\ce{¦(l)}', '(l)', true],
    ['(g)', 'Gás', '\\ce{¦(g)}', '(g)', true],
    ['(aq)', 'Aquoso', '\\ce{¦(aq)}', '(aq)', true],
    ['ΔH', 'Variação de entalpia', '\\Delta H'],
    ['pH', 'pH', '\\mathrm{pH}'],
    ['Kₐ', 'Constante de acidez', 'K_a'],
    ['mol/L', 'Mol por litro', '\\mathrm{mol/L}'],
  ]],
  ['Fórmulas', [
    ['x²', 'Expoente', '§^{¦}'], ['x₂', 'Índice', '§_{¦}'],
    ['√x', 'Raiz quadrada', '\\sqrt{¦}'], ['a⁄b', 'Fração', '\\frac{¦}{}'],
    ['±', 'Mais ou menos', '\\pm'], ['×', 'Multiplicação', '\\times'],
    ['÷', 'Divisão', '\\div'], ['·', 'Produto', '\\cdot'],
    ['∞', 'Infinito', '\\infty'], ['°', 'Grau', '§^{\\circ}'],
    ['∑', 'Somatório', '\\sum'], ['∫', 'Integral', '\\int'],
    ['∂', 'Derivada parcial', '\\partial'], ['∇', 'Nabla', '\\nabla'],
    ['≈', 'Aproximadamente', '\\approx'], ['≠', 'Diferente', '\\neq'],
    ['≤', 'Menor ou igual', '\\leq'], ['≥', 'Maior ou igual', '\\geq'],
    ['∝', 'Proporcional', '\\propto'], ['≡', 'Equivalente', '\\equiv'],
    ['ⁿ√x', 'Raiz de índice n', '\\sqrt[n]{¦}'], ['x̄', 'Média', '\\bar{¦}'],
    ['x⃗', 'Vetor', '\\vec{¦}'], ['|x|', 'Módulo', '\\left|¦\\right|'],
    ['∓', 'Menos ou mais', '\\mp'], ['∼', 'Da ordem de', '\\sim'],
    ['≪', 'Muito menor', '\\ll'], ['≫', 'Muito maior', '\\gg'],
    ['∏', 'Produtório', '\\prod'], ['∮', 'Integral fechada', '\\oint'],
    ['lim', 'Limite', '\\lim_{¦}'], ['log', 'Logaritmo', '\\log'],
    ['ln', 'Logaritmo natural', '\\ln'], ['ℏ', 'Constante de Planck reduzida', '\\hbar'],
    ['…', 'Reticências', '\\ldots'], ['°C', 'Grau Celsius', '^{\\circ}\\mathrm{C}'],
  ]],
  ['Conjuntos e lógica', [
    ['∈', 'Pertence', '\\in'], ['∉', 'Não pertence', '\\notin'], ['⊂', 'Contido', '\\subset'],
    ['⊆', 'Contido ou igual', '\\subseteq'], ['∪', 'União', '\\cup'], ['∩', 'Interseção', '\\cap'],
    ['∅', 'Conjunto vazio', '\\emptyset'], ['∀', 'Para todo', '\\forall'], ['∃', 'Existe', '\\exists'],
    ['∴', 'Portanto', '\\therefore'], ['ℕ', 'Números naturais', '\\mathbb{N}'], ['ℤ', 'Números inteiros', '\\mathbb{Z}'],
    ['ℚ', 'Números racionais', '\\mathbb{Q}'], ['ℝ', 'Números reais', '\\mathbb{R}'], ['ℂ', 'Números complexos', '\\mathbb{C}'],
    ['¬', 'Não', '\\neg'], ['∧', 'E', '\\wedge'], ['∨', 'Ou', '\\vee'],
  ]],
  ['Setas', [
    ['→', 'Seta à direita', '\\rightarrow', '->'], ['⇌', 'Equilíbrio', '\\rightleftharpoons', '<=>'],
    ['←', 'Seta à esquerda', '\\leftarrow', '<-'], ['↔', 'Nos dois sentidos', '\\leftrightarrow', '<->'],
    ['⇒', 'Implica', '\\Rightarrow'], ['⇔', 'Se e somente se', '\\Leftrightarrow'],
    ['↑', 'Seta para cima', '\\uparrow', '^'], ['↓', 'Seta para baixo', '\\downarrow', 'v'],
    ['→Δ', 'Reação com aquecimento', '\\xrightarrow{\\Delta}', '->[\\Delta]'], ['↦', 'Leva a', '\\mapsto'],
    ['⟶', 'Seta longa', '\\longrightarrow', '->'], ['⇐', 'É implicado por', '\\Leftarrow'],
  ]],
  ['Letras gregas', [
    ['α', 'Alfa', '\\alpha'], ['β', 'Beta', '\\beta'], ['Δ', 'Delta maiúsculo', '\\Delta'],
    ['π', 'Pi', '\\pi'], ['γ', 'Gama', '\\gamma'], ['δ', 'Delta', '\\delta'],
    ['ε', 'Épsilon', '\\varepsilon'], ['θ', 'Teta', '\\theta'], ['λ', 'Lambda', '\\lambda'],
    ['μ', 'Mi', '\\mu'], ['ν', 'Ni', '\\nu'], ['ρ', 'Rô', '\\rho'], ['σ', 'Sigma', '\\sigma'],
    ['τ', 'Tau', '\\tau'], ['φ', 'Fi', '\\varphi'], ['χ', 'Qui', '\\chi'],
    ['ψ', 'Psi', '\\psi'], ['ω', 'Ômega', '\\omega'], ['Σ', 'Sigma maiúsculo', '\\Sigma'],
    ['Ω', 'Ômega maiúsculo', '\\Omega'],
    ['ζ', 'Zeta', '\\zeta'], ['η', 'Eta', '\\eta'], ['κ', 'Capa', '\\kappa'], ['ξ', 'Csi', '\\xi'],
    ['Γ', 'Gama maiúsculo', '\\Gamma'], ['Θ', 'Teta maiúsculo', '\\Theta'], ['Λ', 'Lambda maiúsculo', '\\Lambda'],
    ['Π', 'Pi maiúsculo', '\\Pi'], ['Φ', 'Fi maiúsculo', '\\Phi'], ['Ψ', 'Psi maiúsculo', '\\Psi'],
  ]],
];

const catalogo = new Map(grupos.flatMap(([, itens]) => itens.map(item => [item[0], item])));

// Examina só o trecho anterior ao cursor, uma vez por clique.
export function contexto(antes) {
  const tokens = /%[^\n]*|\\verb\*?([^\sA-Za-z]).*?\1|\\begin\{(verbatim\*?|lstlisting|minted|comment)\}[\s\S]*?\\end\{\2\}|\\(?:begin|end)\{(?:math|displaymath|equation|align|alignat|gather|multline|flalign|eqnarray)\*?\}|\\ce\s*\{|\\[a-zA-Z]+|\\.|[{}]|\${1,2}/g;
  let modo = '', ce = 0;
  for (const [t] of antes.matchAll(tokens)) {
    if (t[0] === '%' || t.startsWith('\\verb') || (t.includes('\\end{') && t.startsWith('\\begin{'))) continue;
    if (t.startsWith('\\ce') && t.endsWith('{')) ce++;
    else if (ce && t === '{') ce++;
    else if (ce && t === '}') ce--;
    else if (t[0] === '$') modo = modo === t ? '' : modo || t;
    else if (t === '\\(' || t === '\\[' || t.startsWith('\\begin{')) modo = t;
    else if (t === '\\)' || t === '\\]' || t.startsWith('\\end{')) modo = '';
  }
  return { matematica: !!modo, ce: ce > 0 };
}

export function trecho(simbolo, antes, selecao, depois) {
  const [, , modelo, seta, comando] = catalogo.get(simbolo);
  const { matematica, ce } = contexto(antes);
  if (ce && seta && /^[(^]/.test(seta)) return [seta, seta.length];    // carga e estado físico colam na fórmula
  if (ce && seta) {
    const texto = (/\s$/.test(antes) ? '' : ' ') + seta + (/^\s/.test(depois) ? '' : ' ');
    return [texto, texto.length];
  }
  const base = modelo.includes('§');
  const envolver = !comando && !matematica && !ce;
  const abrir = envolver ? '\\(' : '', fechar = envolver ? '\\)' : '';
  if (envolver && (base || modelo.includes('¦'))) {
    const m = selecao.match(/^(?:\\\(([\s\S]*?)\\\)|\$([^$]+)\$)$/);
    if (m) selecao = m[1] ?? m[2];
  }
  const [inicio, fim] = modelo.split('¦');
  const prefixo = abrir + inicio.replace('§', () => selecao);
  const valor = base || fim === undefined ? '' : selecao;
  const separar = !envolver && /\\[A-Za-z]+$/.test(modelo) && /^[A-Za-z]/.test(depois);
  const texto = prefixo + valor + (fim ?? '') + fechar + (separar ? '{}' : '');
  let cursor = texto.length;
  if (fim !== undefined && (base || !valor)) cursor = prefixo.length;
  else if (simbolo === 'a⁄b') cursor = texto.length - fechar.length - 1;
  return [texto, cursor];
}

export function criarSimbolos(cm, pref, gravar) {
  const faixa = document.querySelector('#rapidos'), painel = document.querySelector('#simbolos');
  const legenda = document.querySelector('#explicacao'), codigo = document.querySelector('#exemplo');
  function inserir(s) {
    const de = cm.getCursor('from'), ate = cm.getCursor('to');
    const antes = cm.getRange({ line: 0, ch: 0 }, de);
    const depois = cm.getLine(ate.line).slice(ate.ch);
    const [texto, deslocamento] = trecho(s, antes, cm.getSelection(), depois);
    painel.hidePopover();
    cm.closeHint();
    cm.operation(() => {
      cm.replaceRange(texto, de, ate, 'simbolo');
      cm.setCursor(cm.posFromIndex(antes.length + deslocamento));
    });
    cm.focus();
  }
  function botao(s, comDesenho) {
    const [, nome, modelo, , , desenho] = catalogo.get(s);
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = s;
    if (comDesenho === true && desenho) {
      const d = document.createElement('i');
      d.style.maskImage = `url(miniaturas/${desenho}.png)`;
      b.prepend(d);
    }
    b.dataset.simbolo = s;
    const exemplo = modelo.replace('§', 'x').replace('¦', '…').replace('{}', '{…}');
    b.title = nome + '  ·  ' + exemplo;
    b.setAttribute('aria-label', nome);
    b.onmouseenter = b.onfocus = () => {
      legenda.textContent = nome;
      codigo.textContent = exemplo;
    };
    b.onmousedown = e => e.preventDefault();
    b.onclick = () => {
      if (!painel.contains(b) || !editar) return inserir(s);
      pref.favoritos = pref.favoritos.includes(s) ? pref.favoritos.filter(v=>v!==s) : [...pref.favoritos,s];
      atualizar();gravar();
    };
    return b;
  }
  // f1 a f6 são as cores de família de app.css; as mesmas da faixa valem no painel.
  const cores = ['f1', 'f3', 'f4', 'f1', 'f6', 'f1'];
  for (const grupos of ['x² x₂ √x a⁄b|→ ⇌|H₂O|± × ≈ ∞|α β Δ π|≤ ≥ ≠ ≡', '∑ ∫ ∂ °|← ↔|Na⁺|÷ · ∼ ∝|γ θ λ μ|σ ω Ω ρ']) {
    const linha = document.createElement('div');
    linha.className = 'linha';
    grupos.split('|').forEach((itens, i) => {
      const grupo = document.createElement('div');
      grupo.className = cores[i];
      grupo.append(...itens.split(' ').map(s => botao(s)));
      linha.append(grupo);
    });
    faixa.append(linha);
  }
  for (const [nome, itens] of grupos) {
    const titulo = document.createElement('h2'), grade = document.createElement('div');
    titulo.textContent = nome;
    grade.className = { Fórmulas: 'grade f1', 'Conjuntos e lógica': 'grade f5', Setas: 'grade f3', 'Letras gregas': 'grade f6',
      Estruturas: 'grade quimica desenhos f4', 'Reações e mecanismos': 'grade quimica desenhos largos f4', Projeções: 'grade quimica desenhos f4' }[nome] ?? 'grade quimica f4';
    grade.setAttribute('role', 'group');
    grade.setAttribute('aria-label', nome);
    grade.append(...itens.map(([s]) => botao(s, true)));
    painel.append(titulo, grade);
  }
  const busca = document.querySelector('#buscarSimbolo'), modo=document.querySelector('#editarFavoritos');
  const titulo=document.createElement('h2'), fav=document.createElement('div');
  titulo.textContent='Favoritos';
  fav.className='grade f2 favoritos';
  document.querySelector('#previaSimbolo').after(titulo,fav);
  let editar=false;
  const normal=s=>s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'');
  function atualizar() {
    modo.setAttribute('aria-pressed',editar);
    modo.textContent=editar?'✓ Concluir':'☆ Favoritos';
    fav.replaceChildren(...pref.favoritos.filter(s=>catalogo.has(s)).map(s => botao(s)));
    for(const grade of painel.querySelectorAll('.grade')){
      for(const b of grade.children){
        b.hidden=!normal(b.title+' '+b.textContent).includes(normal(busca.value.trim()));
        b.classList.toggle('favorito',pref.favoritos.includes(b.dataset.simbolo));
      }
      grade.hidden=grade.previousElementSibling.hidden=![...grade.children].some(b=>!b.hidden);
    }
    legenda.textContent=editar?'Clique para marcar ou desmarcar':'Inserir símbolo';
    codigo.textContent='';
  }
  modo.onclick=()=>{editar=!editar;atualizar()};
  busca.oninput=atualizar;
  busca.onkeydown=e=>{if(e.key==='Enter')painel.querySelector('.grade:not([hidden]) button:not([hidden])')?.click()};
  painel.addEventListener('beforetoggle', e => {
    if (e.newState === 'open') {
      editar=false;busca.value='';atualizar();
      codigo.textContent = '';
      const r = document.querySelector('#maisSimbolos').getBoundingClientRect();
      painel.style.left = Math.max(8, r.right - 390) + 'px';
      painel.style.top = document.querySelector('#faixaSimbolos').getBoundingClientRect().bottom + 4 + 'px';
      painel.style.maxHeight = (innerHeight - parseFloat(painel.style.top) - 10) + 'px';
      painel.scrollTop = 0;
    }
  });
}

