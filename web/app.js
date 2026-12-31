import { $, el, normalizar } from './util.js';
import { celula, elemento, montarTabela } from './tabela.js';
import { criarEspaco } from './espaco.js';
import { contexto } from './simbolos.js';
import { integrar } from './ciencia.js';
import { criarVisor, pngDoPdf } from './visor.js';
import { criarOrtografia } from './ortografia.js';
import { AMBIENTES, COMANDOS, bloco, cursorEm } from './comandos.js';

const icone = nome => { const t = document.createElement('template'); t.innerHTML = `<svg aria-hidden="true"><use href="#i-${nome}"/></svg>`; return t.content.firstChild; };

let api, proj = { nome: null, arquivos: [], recentes: [], modelos: [] };
let ativo = null, tipo = null;                             // arquivo aberto; 'texto' ou 'imagem'
let quimicos = [], problemas = [];

function status(texto, classe = '') {
  const aviso = $('#avisoInicio');
  aviso.hidden = !texto || classe !== 'erro';
  aviso.textContent = texto;
  Object.assign($('#status'), { textContent: texto, className: classe, title: texto });
}
// Toda ação passa por aqui: nenhuma falha fica em silêncio.
const tentar = f => async (...a) => {
  try { return await f(...a); } catch (e) { console.error(e); status(e.message || String(e), 'erro'); }
};

function habilitar() {
  const regra = { projeto: !!proj.nome, arquivo: !!ativo, texto: tipo === 'texto', pdf: !!temPdf };
  for (const [nome, sim] of Object.entries(regra)) document.querySelectorAll('.precisa-' + nome).forEach(b => b.disabled = !sim);
}

// ---------- editor ----------
let corretor = true;                                       // sublinhar erros de ortografia
let carregando = false, relogio, sujo = false, conflito = null;
let seq = Date.now(), ultimo = Promise.resolve(), enviando = false;          // ordem dos rascunhos

const cm = CodeMirror($('#codigo'), {
  mode: 'stex', lineNumbers: true, lineWrapping: true, matchBrackets: true, autoCloseBrackets: { pairs: '()[]{}\'\'""$$' },
  phrases: {
    'Search:': 'Buscar:', '(Use /re/ syntax for regexp search)': '(aceita /regex/)', 'Replace?': 'Substituir?', 'Replace:': 'Substituir:',
    'Replace all:': 'Substituir tudo:', 'With:': 'Por:', 'Replace with:': 'Substituir por:', Yes: 'Sim', No: 'Não', All: 'Tudo', Stop: 'Parar',
  },
  extraKeys: {
    'Ctrl-Space': () => sugerir(true), Tab: tab, 'Ctrl-F': 'findPersistent',
    'Ctrl-.': () => acoes.corrigir(), 'Ctrl-B': () => envolver('textbf'), 'Ctrl-I': () => envolver('textit'), 'Ctrl-J': () => acoes.verpdf(),
  },
});

let espaco, ciencia, parcial=null;

cm.on('change', (_, m) => {
  if (carregando || tipo !== 'texto') return;
  sujo = true;
  if (m.origin !== 'pacote' && /\.(tex|bib|sty|cls)$/i.test(ativo)) agendar(true);
  status('Salvando…');
  seq++;
  if (!enviando) ultimo = enviarRascunho();
  clearTimeout(relogio);
  // No preâmbulo salva antes: é ao salvar que o LaTeX à espera relê essa parte.
  relogio = setTimeout(salvar, cm.getRange({ line: 0, ch: 0 }, m.from).includes('\\begin{document}') ? 600 : 250);

  for (let i = m.from.line; i < m.from.line + m.text.length; i++) cm.removeLineClass(i, 'background', 'linha-erro');
  if (m.origin === '+input' || (m.origin === '+delete' && cm.state.completionActive)) sugerir(false);
});

cm.on('paste', (_, e) => {
  const d = e.clipboardData, imagem = [...d.files].find(f => f.type.startsWith('image/'));
  if (!imagem || d.getData('text/plain') || !/\.tex$/i.test(ativo)) return;    // Word e Excel mandam texto e imagem: vale o texto
  e.preventDefault();
  tentar(colarImagem)(imagem);
});

async function colarImagem(imagem) {
  const rel = ativo;
  status('Colando a imagem…');
  const url = await new Promise((ok, erro) => { const l = new FileReader(); l.onload = () => ok(l.result); l.onerror = () => erro(l.error); l.readAsDataURL(imagem); });
  const caminho = await api.colar_imagem(url.split(',')[1], imagem.type, rel);
  listar(await api.projeto());
  if (rel !== ativo) return status(`Imagem salva em ${caminho}`);
  const c = cm.getCursor('from'), linha = cm.getLine(c.line), comando = `\\includegraphics[width=0.8\\linewidth]{${caminho}}`;
  if (linha.trim() || cm.somethingSelected()) cm.replaceSelection(comando);
  else {                                                   // linha vazia: figura completa, cursor na legenda
    const [texto, onde] = cursorEm(bloco('figure', linha).replace(/\\includegraphics.*/, () => comando));
    const de = { line: c.line, ch: linha.length };
    cm.replaceRange(texto, de);
    cm.setCursor(cm.posFromIndex(cm.indexFromPos(de) + onde));
  }
  status(`Imagem salva em ${caminho}`);
}

const ortografia = criarOrtografia(cm, $('#correcoes'), {
  chamar: (nome, x) => api[nome](x),
  ligada: () => corretor && tipo === 'texto' && /\.(tex|md|txt)$/i.test(ativo),
  tentar,
});

// Uma só transferência ativa, com o texto mais recente no próximo envio.
async function enviarRascunho() {
  enviando = true;
  try {
    let enviado;
    do {
      enviado = seq;
      if (await api.rascunho(ativo, cm.getValue(), enviado) === false) status('Sem cópia de recuperação. Salve o arquivo.', 'erro');
    } while (enviado !== seq);
  } finally {
    enviando = false;
  }
}

function porTexto(texto) {
  carregando = true;
  cm.setValue(texto);
  cm.clearHistory();
  carregando = false;
}

// O LaTeX segura o arquivo enquanto compila: espera ele soltar em vez de falhar.
async function gravarPendente(forcar = false) {
  for (;;) {
    const r = await api.gravar_pendente(forcar);
    if (!r.ocupado) return r;
    await new Promise(ok => setTimeout(ok, 300));
  }
}

// Devolve true quando o que está na tela foi para o disco.
async function salvar() {
  clearTimeout(relogio);
  if (conflito) return conflito;
  if (!sujo) return true;
  try {
    await ultimo;
    const gravando = seq, r = await gravarPendente();
    if (r.conflito) return await (conflito ??= resolverConflito(r.conflito).finally(() => conflito = null));
    if (gravando !== seq) return salvar();
    sujo = false; status('Salvo');
    return true;
  } catch (e) {
    console.error(e);
    status('Não foi possível salvar: ' + e.message, 'erro');
    return false;
  }
}

async function resolverConflito(rel) {
  const r = await perguntar({
    titulo: `“${rel}” mudou fora do QuimTex`,
    texto: 'Se mantiver a sua versão, a do disco vai para o Histórico. Se carregar a do disco, seu rascunho vai para o Histórico.',
    botoes: [{ acao: 'disco', rotulo: 'Carregar a do disco' }, { acao: 'minha', rotulo: 'Manter a minha', classe: 'primario' }],
  });
  if (!r) { status('Não salvo: o arquivo mudou fora do QuimTex', 'erro'); return false; }
  if (r.acao === 'minha') await gravarPendente(true);
  else await api.descartar();
  sujo = false;
  if (r.acao === 'disco') await recarregar(rel);
  status('Salvo');
  return true;
}

function envolver(cmd) {
  const s = cm.getSelection();
  cm.replaceSelection(`\\${cmd}{${s}}`);
  if (!s) { const c = cm.getCursor(); cm.setCursor({ line: c.line, ch: c.ch - 1 }); }
  cm.focus();
}

const chavesFixas = new Map(COMANDOS.map(x => [x, normalizar(x)]));
let indiceComandos;
cm.on('change', (_, m) => {
  if (m.origin === 'setValue' || m.text.length > 1 || m.removed.length > 1 ||
      /command|[{}]/.test([...m.text, ...m.removed].join('')) ||
      cm.getLine(m.from.line)?.includes('command')) indiceComandos = null;
});

function sugerir(manual) {
  const c = cm.getCursor(), linha = cm.getLine(c.line), antes = linha.slice(0, c.ch), depois = linha.slice(c.ch);
  const achar = re => [...new Set([...cm.getValue().matchAll(re)].map(m => m[1]))];
  const recuo = linha.match(/^\s*/)[0];
  // Cada item: o que aparece na lista e o modelo inserido no lugar de `de`..cursor (+ `ate` letras adiante).
  const comandos = () => {
    const meus = indiceComandos ??= [...cm.getValue().matchAll(/\\(?:re|provide)?newcommand\*?\s*\{?\\([a-zA-Z]+)\}?(?:\[(\d)\])?/g)].map(m => m[1] + '{}'.repeat(m[2] ?? 0));
    const itens = [...new Set([...meus, ...COMANDOS])].map(x => ({
      chave: x, mostra: '\\' + x, modelo: '\\' + (/^[{[]/.test(depois) ? x.match(/^[a-zA-Z]+\*?/)[0] : x),
    }));
    const blocos = Object.keys(AMBIENTES).map(n => ({ chave: `begin{${n}}`, mostra: `\\begin{${n}}`, modelo: bloco(n, recuo) }));
    return depois[0] === '{' ? itens : [itens.find(x => x.chave === 'begin{}'), ...blocos, ...itens.filter(x => x.chave !== 'begin{}')];
  };
  const nomes = lista => lista.map(x => ({ chave: x, mostra: x, modelo: x }));
  const ambientes = () => {
    const texto = cm.getValue(), aberto = texto.split('\\begin{').length > texto.split('\\end{').length;
    const todos = [...new Set([...Object.keys(AMBIENTES), ...achar(/\\newenvironment\*?\{([^}]+)\}/g)])];
    return aberto && /^\}?\s*$/.test(depois) ? todos.map(n => ({ chave: n, mostra: n, modelo: bloco(n, recuo), volta: 7, ate: depois[0] === '}' ? 1 : 0 })) : nomes(todos);
  };
  const FONTES = [
    [/\\(?:quimica|formula|massa|funcao|iupac|condensada|percentual|lewis|estrutura)\s*(?:\[[^\]]*\])?\s*\{([^}]*)$/, () => nomes(quimicos)],
    // Numa reação, completa só o composto depois do último sinal ou seta.
    [/\\(?:reacao|mecanismo)\s*(?:\[[^\]]*\])?\s*\{(?:[^}]*(?:\s\+|[>→⇌↔\]])\s*)?(?:\d+\s+)?([^}]*)$/, () => nomes(quimicos)],
    [/\\balancear\s*\{([^}]*)$/, () => nomes(['H2 + O2 -> H2O', 'Fe + O2 -> Fe2O3', 'Ca(OH)2 + HCl -> CaCl2 + H2O'])],
    [/\\(?:include|input)\s*\{([^}]*)$/, () => nomes([...new Set([...proj.arquivos.filter(a => a !== ativo && a.endsWith('.tex')).map(a => a.slice(0, -4)), 'quimica'])])],
    [/\\begin\{([^}]*)$/, ambientes],
    [/\\end\{([^}]*)$/, () => nomes([...new Set([...achar(/\\begin\{([^}]+)\}/g).reverse(), ...Object.keys(AMBIENTES)])])],
    [/\\(?:eq|page|auto)?ref\{([^}]*)$/, () => nomes([...new Set([...(ciencia?.indice().rotulos||[]),...achar(/\\label\{([^}]+)\}/g)])])],
    [/\\cite\w*(?:\[[^\]]*\])?\{(?:[^}]*,\s*)?([^},]*)$/, () => nomes((ciencia?.indice().refs||[]).map(r=>r.chave))],
    [/\\includegraphics(?:\[[^\]]*\])?\{([^}]*)$/, () => nomes(proj.arquivos.filter(a => /\.(png|jpe?g|pdf)$/i.test(a)))],
    [/(?<!\\)(?:\\\\)*\\([a-zA-Z]*)$/, comandos, 1],         // número par de barras é quebra de linha
  ];
  if (manual) FONTES.push([/()$/, comandos]);
  for (const [re, fonte, barra = 0] of FONTES) {
    const m = antes.match(re);
    if (!m) continue;
    const q = normalizar(m[1]), prefixos = [], outros = [], list = [];
    for (const item of fonte()) {
      if (item.chave.startsWith(m[1])) list.push(item);
      else {
        const chave = chavesFixas.get(item.chave) ?? normalizar(item.chave);
        if (chave.startsWith(q)) prefixos.push(item);
        else if (q.length > 1 && chave.includes(q)) outros.push(item);
      }
    }
    list.push(...prefixos, ...outros);
    if (!list.length) break;
    const from = { line: c.line, ch: c.ch - m[1].length - barra };
    cm.showHint({
      completeSingle: false,
      extraKeys: { Enter: (cm, lista) => { lista.close(); cm.execCommand('newlineAndIndent'); } },   // só o Tab aceita: Enter após \par não vira \part
      hint: () => ({ from, to: cm.getCursor(), list: list.map(x => ({ displayText: x.mostra, hint: () => inserir(x, from) })) }),
    });
    return;
  }
  cm.closeHint();                                          // a lista antiga não vale mais para o que está escrito
}

function inserir({ modelo, volta = 0, ate = 0 }, from) {
  const [texto, onde] = cursorEm(modelo), de = { line: from.line, ch: from.ch - volta }, fim = cm.getCursor();
  cm.replaceRange(texto, de, { line: fim.line, ch: fim.ch + ate }, 'complete');
  cm.setCursor(cm.posFromIndex(cm.indexFromPos(de) + onde));
  if (modelo.includes('{')) setTimeout(() => sugerir(false));   // \ref{}, \quimica{}... já abrem a próxima lista
}

// $ abre o par $|$; de novo no par vazio, $$|$$. Em \$ ou para fechar uma fórmula já aberta, só um $. O resto é do closebrackets.
cm.addKeyMap({ "'$'": () => {
  if (cm.somethingSelected() || cm.listSelections().length > 1) return CodeMirror.Pass;
  const c = cm.getCursor(), depois = cm.getLine(c.line)[c.ch] === '$';
  const antes = cm.getRange({ line: 0, ch: 0 }, c).split(/\n\s*\n/).pop();       // fórmula não atravessa parágrafo
  const escapado = /(?<!\\)(?:\\\\)*\\$/.test(antes), dentro = contexto(antes).matematica;
  if (depois && dentro && antes.endsWith('$') && !contexto(antes.slice(0, -1)).matematica) {
    cm.replaceSelection('$$');
    cm.setCursor({ line: c.line, ch: c.ch + 1 });
  } else if (escapado || (dentro && !depois)) cm.replaceSelection('$');
  else return CodeMirror.Pass;
} });

// O desenho em que o cursor está ou, fora de um, o único que começa na linha.
function desenhoNoCursor() {
  const texto = cm.getValue(), c = cm.getCursor(), i = cm.indexFromPos(c), naLinha = [];
  const re = /\\schemestart[\s\S]*?\\schemestop|\\(?:quimica|estrutura|newman|fischer|cadeira|reacao|mecanismo|lewis|chemfig|ce)\s*(?:\[[^\]]*\]\s*)?\{/g;
  for (let m; (m = re.exec(texto));) {
    let fim = re.lastIndex;
    if (m[0].endsWith('{')) for (let abertas = 1; abertas && fim < texto.length; fim++) {
      if (texto[fim] === '\\') fim++;
      else abertas += { '{': 1, '}': -1 }[texto[fim]] ?? 0;
    }
    if (/^\\(?:quimica|estrutura|newman|fischer|cadeira)/.test(m[0]))      // o texto de baixo: \quimica{benzeno}[Benzeno]
      fim += texto.slice(fim).match(/^\[(?:[^\]{}]|\{[^{}]*\})*\]/)?.[0].length ?? 0;
    const trecho = texto.slice(m.index, fim);
    if (m.index <= i && i <= fim) return trecho;
    if (cm.posFromIndex(m.index).line === c.line) naLinha.push(trecho);
    re.lastIndex = fim;
  }
  return naLinha.length === 1 ? naLinha[0] : null;
}

// Tab dentro de {} pula para o próximo {} ou para fora; fora disso, recua.
function tab() {
  const c = cm.getCursor(), m = !cm.somethingSelected() && cm.getLine(c.line).slice(c.ch).match(/^[}\]](?:[_^]?[{[])?/);
  if (m) cm.setCursor({ line: c.line, ch: c.ch + m[0].length }); else cm.execCommand('defaultTab');
}

function secoes() { ciencia?.atualizar(); }

function irLinha(n) {
  if (document.body.dataset.layout === 'pdf') mudarLayout('dividido');
  cm.setCursor({ line: n - 1, ch: 0 });
  cm.scrollIntoView(null, cm.getScrollInfo().clientHeight / 2);
  cm.focus();
}

// ---------- arquivos e projeto ----------
let trocando = false;
async function abrirArquivo(rel) {
  if (trocando) return false;
  trocando = true;
  cm.setOption('readOnly', true);
  try { return await salvar() && await carregarArquivo(rel); }
  finally { trocando = false; cm.setOption('readOnly', false); }
}

// Sem salvar antes: o conflito recarrega por aqui, e salvar() esperaria o próprio conflito.
async function carregarArquivo(rel) {
  const r = await api.ler(rel);
  if (r.erro) { status(r.erro, 'erro'); return false; }
  espaco.sair(ativo);
  ativo = rel;
  tipo = r.imagem ? 'imagem' : 'texto';
  if (r.imagem) Object.assign($('#imagem img'), { src: r.imagem, alt: rel });
  mostrarPainel();
  porTexto(r.texto ?? '');
  cm.setOption('mode', /\.(tex|sty|cls|bib)$/.test(rel) ? 'stex' : null);
  espaco.entrar(rel,proj.arquivos);
  if (r.recuperar !== undefined) {
    const escolha = await perguntar({
      titulo:'Rascunho recuperado · '+rel,
      texto:'O texto abaixo difere do arquivo salvo. A outra versão ficará no Histórico.',
      corpo:[el('pre',{textContent:r.recuperar})],amplo:true,
      botoes:[{acao:'disco',rotulo:'Usar arquivo salvo'},{acao:'recuperar',rotulo:'Recuperar',classe:'primario'}]
    });
    const usar=escolha?.acao==='recuperar';
    await api.tratar_rascunho(rel,usar);
    if(usar) { cm.setValue(r.recuperar); await salvar(); }
    else if(!escolha)status('Rascunho guardado no Histórico');
  }
  secoes();
  marcarLinhas();
  ortografia.conferir();
  return true;
}

async function recarregar(rel) {                           // mantém o cursor no lugar
  const cursor = cm.getCursor(), { top } = cm.getScrollInfo();
  if (await carregarArquivo(rel)) { cm.setCursor(cursor); cm.scrollTo(0, top); }
}

function fecharArquivo() {
  ativo = tipo = null;
  sujo = false;
  porTexto('');
  secoes();
  mostrarPainel();
}

function mostrarPainel() {
  $('#aba').textContent = ativo ?? 'Escolher documento';
  $('#faixaSimbolos').hidden = tipo !== 'texto' || !/\.(tex|sty|cls)$/i.test(ativo);
  $('#codigo').hidden = tipo !== 'texto';
  $('#imagem').hidden = tipo !== 'imagem';
  $('#vazio').hidden = !!tipo;
  $('#vazio').replaceChildren(
    el('p', { textContent: 'Nenhum documento aberto' }),
    el('p', { className: 'fraco', textContent: 'Escolha um documento no menu acima ou crie um novo.' }),
    el('button', { className: 'primario', textContent: 'Novo arquivo', onclick: tentar(() => acoes.criar()) }));
  for (const li of $('#arquivos').children) {
    li.classList.toggle('ativo', li.rel === ativo);
    li.firstChild.setAttribute?.('aria-current', li.rel === ativo);
  }
  habilitar();
}

const IMAGEM = /\.(png|jpe?g|gif|svg|webp)$/i;
function listar(p) {
  proj = p;
  $('#titulo span').textContent = p.nome ?? 'Nenhum projeto';
  document.title = p.nome ? `${p.nome} - QuimTex` : 'QuimTex';
  const botao = (nome, rotulo, f) => { const b = el('button', { className: 'icone', title: rotulo, onclick: tentar(f) }, icone(nome)); b.setAttribute('aria-label', rotulo); return b; };
  $('#arquivos').replaceChildren(...p.arquivos.filter(a => /\.(tex|bib|sty|cls)$/i.test(a) || IMAGEM.test(a)).map(a => {
    const pasta = a.slice(0, a.lastIndexOf('/') + 1);
    return Object.assign(el('li', {},
      el('button', { className: 'nome', title: a, onclick: tentar(() => a !== ativo && abrirArquivo(a)) },
        icone(IMAGEM.test(a) ? 'imagem' : 'texto'),
        el('span', {}, el('span', { className: 'fraco', textContent: pasta }), a.slice(pasta.length))),
      botao('renomear', `Renomear ${a}`, () => renomear(a)), botao('apagar', `Apagar ${a}`, () => apagar(a))), { rel: a });
  }));
  mostrarPainel();
}

// Página inicial
function quando(segundos) {
  if (!segundos) return '';
  const passou = Date.now() / 1000 - segundos, fmt = new Intl.RelativeTimeFormat('pt-BR', { numeric: 'auto' });
  if (passou < 60) return 'editado agora';
  const [unidade, tamanho] = [['year', 31557600], ['month', 2629800], ['week', 604800], ['day', 86400], ['hour', 3600], ['minute', 60]].find(([, t]) => passou >= t);
  return 'editado ' + fmt.format(-Math.floor(passou / tamanho), unidade);
}
montarTabela($('#tabela'));

function recentes() {
  const busca = normalizar($('#filtro').value.trim());
  const fixos = new Set(proj.fixos);
  const caminhos = proj.recentes.filter(p => normalizar(p).includes(busca)).sort((a,b)=>Number(fixos.has(b))-Number(fixos.has(a)));
  ciencia.limpar();
  const itens = caminhos.map((pasta,i) => {
    const nome = pasta.split(/[\\/]/).filter(Boolean).at(-1) || pasta;
    const organizar = async (acao,novo) => {
      const p=await api.organizar(pasta,acao,novo);
      proj=p;$('#buscaProjeto').hidden=p.recentes.length<2;recentes();
    };
    const opcoes = tentar(async()=>{
      const r=await perguntar({titulo:nome,texto:pasta,
        botoes:[{acao:'renomear',rotulo:'Renomear…'},{acao:'duplicar',rotulo:'Duplicar…'}]});
      if(!r)return;
      const ren=r.acao==='renomear';
      const d=await perguntar({titulo:ren?'Renomear pasta do projeto':'Duplicar projeto',
        texto:ren?'O nome da pasta também mudará no Windows.':'Cria uma cópia dos arquivos do projeto sem o histórico privado.',
        campos:[{nome:'nome',rotulo:'Novo nome',valor:ren?nome:nome+' - cópia'}],
        botoes:[{acao:'ok',rotulo:ren?'Renomear':'Duplicar',classe:'primario'}]});
      if(d)await organizar(r.acao,d.nome);
    });
    const abrir=el('button', {
      className: 'projeto', title: pasta, onclick: tentar(() => escolher(() => api.abrir_pasta(pasta))),
    }, celula(...elemento(nome, pasta), proj.recentes.indexOf(pasta) + 1),
       el('span', { className: 'local' }, el('strong', { textContent: nome }), el('small', { textContent: [quando(proj.editados?.[pasta]), pasta.split(/[\\/]/).filter(Boolean).at(-2)].filter(Boolean).join(' · ') })),
       icone('entrar'));
    const estrela=el('button',{className:'fixar',textContent:fixos.has(pasta)?'★':'☆',title:fixos.has(pasta)?'Desafixar':'Fixar projeto',onclick:tentar(()=>organizar('fixar',''))});
    estrela.setAttribute('aria-pressed',fixos.has(pasta));
    ciencia.capa(abrir,pasta,i);
    return el('div',{className:'recente'},abrir,estrela,el('button',{className:'maisProjeto',title:'Renomear ou duplicar',textContent:'•••',onclick:opcoes}));
  });
  $('#recentes').replaceChildren(...(itens.length ? itens : [el('p', { className: 'sem-projetos',
    textContent: busca ? 'Nenhum projeto encontrado.' : 'Crie um projeto ou abra uma pasta para começar.' })]));
}
$('#filtro').oninput = recentes;
$('#filtro').onkeydown = e => {
  if (e.key === 'Enter') $('#recentes button')?.click();
};

let navegando = false;
async function escolher(abrir) {
  if (navegando || !api) return;
  navegando = true;
  $('#inicio').inert = true;
  status('');
  try {
    await carregarProjeto(await abrir());
  } finally {
    $('#inicio').inert = false;
    navegando = false;
  }
}

async function voltar() {
  if (navegando || trocando) return;
  cancelarAgenda();
  navegando = true;
  $('main').inert = true;
  try {
    if (!await salvar()) return;
    await espaco.memorizar();
    const p = await api.inicio();
    if (p.conflito) { sujo = true; await salvar(); return; }
    await carregarProjeto(p);
  } finally {
    $('main').inert = false;
    navegando = false;
  }
}

async function carregarProjeto(p) {
  if (!p) return;
  cancelarAgenda();
  if (compilando && p.nome) await api.parar();
  const ultimoArquivo=espaco.iniciar(p);
  parcial=null;$('#parcial').hidden=true;
  const aberto = !!p.nome;
  $('#inicio').hidden = aberto;
  $('header').hidden = $('main').hidden = !aberto;
  sincronizarBarra();
  cm.closeHint();
  for (const painel of document.querySelectorAll('[popover]:popover-open')) painel.hidePopover();
  status('');
  problemas = [];
  ativo = tipo = null;
  listar(p);
  fecharArquivo();
  mostrarProblemas('');
  abrirLogs(false);
  if (!aberto) {
    await mostrarPdf(null, true);
    $('#filtro').value = '';
    $('#buscaProjeto').hidden = p.recentes.length < 2;
    recentes();
    $('#inicio').scrollTop = 0;
    espaco.tutorial('inicio');
    return;
  }
  mudarLayout('dividido');
  const inicial = ultimoArquivo ?? p.arquivos.find(a => /^main\.tex$/i.test(a)) ?? p.arquivos.find(a => /\.tex$/i.test(a));
  if (inicial) await abrirArquivo(inicial);
  await mostrarPdf(await api.pdf_atual(), true, p.sessao?.pdf);
  espaco.pronto();
  espaco.tutorial('editor');
}

// "cap1" vira "cap1.tex" e "partes\cap" vira "partes/cap", como na lista de arquivos.
const caminho = (nome, ext = '.tex') => { const n = nome.replaceAll('\\', '/'); return /\.[^/]+$/.test(n) ? n : n + ext; };

async function renomear(rel) {
  const r = await perguntar({ titulo: 'Renomear arquivo', campos: [{ nome: 'nome', rotulo: 'Novo nome', valor: rel }], botoes: [{ acao: 'ok', rotulo: 'Renomear', classe: 'primario' }] });
  if (!r) return;
  const novo = caminho(r.nome, rel.match(/\.[^./]+$/)?.[0] ?? '');
  if (novo === rel || !await salvar()) return;
  const p = await api.renomear(rel, novo), aberto = rel === ativo;
  espaco.remover(rel,novo);
  if (aberto) fecharArquivo();
  listar(p);
  if (aberto) await abrirArquivo(novo);
}

async function apagar(rel) {
  const r = await perguntar({ titulo: `Apagar “${rel}”?`, texto: 'O arquivo vai para .historico/lixeira, dentro do projeto.', botoes: [{ acao: 'ok', rotulo: 'Apagar', classe: 'perigo' }] });
  if (!r || !await salvar()) return;
  const p = await api.apagar(rel);
  const proximo=espaco.remover(rel);
  if (rel === ativo) fecharArquivo();
  listar(p);
  if (!ativo && proximo) await abrirArquivo(proximo);
}

// Opções com a miniatura de cada uma; o valor fica no próprio grupo, como em um select.
function cartoes({ rotulo, opcoes }) {
  const grupo = el('fieldset', { className: 'cartoes', value: opcoes[0], onchange: e => { grupo.value = e.target.value; } }, el('legend', { textContent: rotulo }),
    ...opcoes.map((o, i) => el('label', {}, el('input', { type: 'radio', name: 'cartao', value: o, checked: !i }),
      el('img', { src: `miniaturas/modelo-${normalizar(o).replace(/\W+/g, '-')}.png`, alt: '' }), o)));
  return grupo;
}

// Um diálogo por vez; devolve null se cancelar, ou { acao, ...campos }.
let fila = Promise.resolve();
function perguntar(opcoes) {
  return fila = fila.then(() => new Promise(ok => {
    const { titulo, texto, campos = [], corpo = [], botoes, amplo } = opcoes, d = $('#dialogo');
    const entradas = campos.map(c => c.cartoes ? cartoes(c) : c.opcoes
      ? el('select', {}, ...c.opcoes.map(o => el('option', { textContent: o })))
      : el('input', { value: c.valor ?? '', placeholder: c.exemplo ?? '', required: true, spellcheck: false }));
    function concluir(acao) {
      if (!d.open) return;
      const valores = Object.fromEntries(campos.map((c, i) => [c.nome, entradas[i].value.trim()]));
      d.close(acao);
      ok(acao ? {acao, ...valores} : null);
    }
    d.firstElementChild.onsubmit = e => { e.preventDefault(); concluir(e.submitter?.value || botoes[0]?.acao || ''); };
    d.oncancel = e => { e.preventDefault(); concluir(''); };
    d.firstElementChild.replaceChildren(el('h2', { textContent: titulo }), ...(texto ? [el('p', { textContent: texto })] : []),
      ...campos.map((c, i) => c.cartoes ? entradas[i] : el('label', {}, c.rotulo, entradas[i])), ...corpo,
      el('div', { className: 'fim' }, el('button', { type: 'button', textContent: 'Cancelar', onclick: () => concluir('') }),
        ...botoes.map(b => el('button', { value: b.acao, textContent: b.rotulo, className: b.classe ?? '' }))));
    d.classList.toggle('amplo', !!amplo);
    d.returnValue = '';
    d.showModal();
    entradas[0]?.focus();
  }));
}

// ---------- compilar e erros ----------
let compilando = false, automatico = false, agenda, pendente = false;
function cancelarAgenda() {
  clearTimeout(agenda);
  pendente = false;
}
let ultimaTecla = 0, intervalo = 220;
function agendar(digitando = false) {
  if (digitando) {
    const agora = performance.now(), distancia = agora - ultimaTecla;
    if (ultimaTecla && distancia < 1100) intervalo = .75 * intervalo + .25 * distancia;
    ultimaTecla = agora;
  }
  cancelarAgenda();
  if (!automatico) return;
  const projeto = proj.recentes[0];
  agenda = setTimeout(tentar(async () => {
    if (!automatico || projeto !== proj.recentes[0] || conflito) return;
    if (compilando) { pendente = true; return; }
    await compilar(true);
  }), Math.round(Math.min(1800, Math.max(800, 600 + intervalo * 2.5))));
}
function mostrarAuto(ligado) {
  automatico = ligado;
  const b = $('#automatico');
  b.setAttribute('aria-pressed', ligado);
  b.title = ligado ? 'Desativar compilação após a pausa na digitação' : 'Compilar automaticamente ao editar';
  if (!ligado) cancelarAgenda();
}
async function compilar(auto = false, capitulo = null) {
  cancelarAgenda();
  if (compilando) return api.parar();
  if (!proj.nome) return;
  const b = $('#compilar');
  compilando = true;
  b.textContent = 'Parar'; b.classList.add('ocupado');
  status('Compilando…');
  mostrarElemento();
  try {
    const projeto = proj.recentes[0], postos = [];
    if (!await salvar() || projeto !== proj.recentes[0]) return;
    let versao = seq;
    let r, rapido = true;
    for (;;) {                                             // termina: um pacote já posto não volta em `faltam`, e `parcial` só vem uma vez
      r = await api.compilar(ativo,capitulo,rapido);
      if (!proj.nome || navegando || projeto !== proj.recentes[0]) return;
      if (versao !== seq && automatico && /\.(tex|bib|sty|cls)$/i.test(ativo)) return;    // o Auto já vai compilar o texto novo
      if (r.ocupado) throw Error('Arquivo ocupado, tente novamente.');
      if (r.conflito) { sujo = true; await salvar(); return; }
      if (r.motor === 'parcial' && r.pdf) {                // mostra já; as referências se acertam na chamada seguinte
        rapido = false;
        await mostrarPdf(r.pdf);
        status('PDF atualizado, acertando as referências…');
        continue;
      }
      if (r.parado || !r.faltam?.length || proj.recentes[0] !== projeto || !await porPacotes(r.principal, r.faltam)) break;
      versao = seq;
      postos.push(...r.faltam);
      status(`Adicionei ${postos.join(' ')} e estou recompilando…`);
    }
    if (r.arquivos && !navegando && projeto === proj.recentes[0]) listar({ ...proj, arquivos: r.arquivos });
    problemas = r.erros.sort((a, b) => (a.tipo === 'aviso') - (b.tipo === 'aviso'));
    mostrarProblemas(r.log);
    const erros = problemas.filter(e => e.tipo === 'erro').length;
    if (r.pdf) {
      await mostrarPdf(r.pdf,!!capitulo || !!parcial,undefined,!!r.capitulo);
      parcial=r.capitulo||null;
      $('#parcial').hidden=!parcial;
      $('#parcial span').textContent=parcial?'Prévia · '+parcial:'';
    }
    if (r.parado) return status('Compilação interrompida');
    if (!auto || !erros) abrirLogs(erros > 0);
    status((!erros ? (r.reutilizado ? 'PDF já atualizado' : 'PDF atualizado · ' + r.segundos.toLocaleString('pt-BR') + ' s') : `${r.pdf ? 'PDF atualizado, mas com' : 'PDF não gerado:'} ${erros} erro${erros > 1 ? 's' : ''}`) + (postos.length ? `. Adicionei ${postos.join(' ')}` : '') + (versao !== seq ? ' (sem o que você digitou agora)' : ''), erros ? 'erro' : '');
  } finally {
    compilando = false;
    mostrarElemento(problemas.filter(e => e.tipo === 'erro').length);
    if (pendente) agendar();
    b.textContent = 'Recompilar'; b.classList.remove('ocupado');
  }
}

// Põe as linhas no preâmbulo do arquivo principal. No arquivo aberto, Ctrl+Z desfaz.
async function porPacotes(rel, linhas) {
  if (rel !== ativo) return api.adicionar_pacotes(rel, linhas);
  let texto, onde;
  do { texto = cm.getValue(); onde = await api.lugar_do_pacote(texto); } while (rel === ativo && texto !== cm.getValue());
  if (onde === null || rel !== ativo) return false;
  cm.replaceRange(linhas.join('\n') + '\n', { line: onde, ch: 0 }, undefined, 'pacote');
  return salvar();
}

function abrirLogs(sim) {
  $('#logs').hidden = !sim;
  $('#botaoLogs').setAttribute('aria-expanded', sim);
}

// A célula do projeto no topo mostra o estado: enchendo, cheia, ou vermelha com o número de erros.
function mostrarElemento(erros = 0) {
  $('#elemento').className = compilando ? 'compilando' : erros ? 'falhou' : '';
  $('#elemento').replaceChildren(...(proj.nome ? [celula(...elemento(proj.nome, proj.recentes[0]), compilando || !erros ? '' : erros)] : []));
}

function mostrarProblemas(log) {
  const erros = problemas.filter(e => e.tipo === 'erro').length, avisos = problemas.length - erros, b = $('#botaoLogs');
  b.textContent = erros ? `Erros (${erros})` : avisos ? `Avisos (${avisos})` : 'Erros';
  b.classList.toggle('erro', erros > 0);
  mostrarElemento(erros);
  $('#logs').replaceChildren(
    ...problemas.map(e => el('div', { className: 'caixa-problema ' + e.tipo }, el('button', {
      className: 'problema ' + e.tipo,
      onclick: tentar(async () => { if (e.arquivo && e.arquivo !== ativo && !await abrirArquivo(e.arquivo)) return; if (e.linha) irLinha(e.linha); }),
    }, icone(e.tipo), el('b', { textContent: e.dica || e.msg }), el('span', { className: 'fraco', textContent: e.linha ? `${e.arquivo || 'linha'}:${e.linha}` : '' }),
    ...(e.dica ? [el('code', { textContent: e.msg })] : [])), ...correcao(e))),
    ...(problemas.length ? [] : [el('p', { className: 'dica', textContent: log ? 'Nenhum erro na última compilação.' : 'Os erros aparecem aqui depois de recompilar.' })]),
    ...(log ? [el('details', {}, el('summary', { textContent: 'Log completo' }), el('pre', { textContent: log }))] : []));
  marcarLinhas();
}

// "Você quis dizer “benzeno”?" ganha um botão que faz a troca na linha do erro.
function correcao(e) {
  const m = e.msg.match(/“([^”]+)”\. Você quis dizer “([^”]+)”\?/);
  if (!m || !e.linha || !e.arquivo) return [];
  return [el('button', { className: 'corrigir', textContent: `Trocar por ${m[2]}`, onclick: tentar(async () => {
    if (e.arquivo !== ativo && !await abrirArquivo(e.arquivo)) return;
    const n = e.linha - 1, ch = cm.getLine(n)?.indexOf(m[1]) ?? -1;
    if (ch < 0) { irLinha(Math.min(e.linha, cm.lineCount())); return status('Esse trecho já mudou. Confira a linha.'); }
    cm.replaceRange(m[2], { line: n, ch }, { line: n, ch: ch + m[1].length });
    irLinha(e.linha);
    if (!compilando) await compilar();                     // compilando, seria "Parar"; a troca já agendou a próxima
  }) })];
}

function marcarLinhas() {
  cm.eachLine(l => { cm.removeLineClass(l, 'background', 'linha-erro'); });
  for (const e of problemas) if (e.tipo === 'erro' && e.linha && e.arquivo === ativo && e.linha <= cm.lineCount()) cm.addLineClass(e.linha - 1, 'background', 'linha-erro');
}

// ---------- PDF ----------
let temPdf = false, ultimoPdf = null;
const visor = criarVisor($('#pdf'), {
  aoFalhar: mensagem => status(mensagem, 'erro'),
  aoMudar({ pagina, total, zoom }) {
    if (document.activeElement !== $('#pagina')) $('#pagina').value = total ? pagina : '–';
    $('#total').textContent = total ? `/ ${total}` : '';
    $('#zoom').textContent = total ? zoom + '%' : '';
  },
  aoDuploClique: tentar(async (n, x, y) => {
    if (parcial) return status('Recompile tudo para sincronizar o código.');
    const alvo = await api.ir_para_codigo(n, x, y);
    if (!alvo) return status('Não achei esse trecho no código');
    if (alvo.arquivo !== ativo && !await abrirArquivo(alvo.arquivo)) return;
    irLinha(alvo.linha);
  }),
});

async function mostrarPdf(caminhoPdf, doInicio, salvo, capitulo=false) {
  if (!doInicio && caminhoPdf && caminhoPdf === ultimoPdf) return;
  temPdf = !!caminhoPdf;
  $('#semPdf').hidden = temPdf;
  habilitar();
  await visor.mostrar(caminhoPdf, doInicio, salvo);
  ultimoPdf = caminhoPdf;
  if(caminhoPdf) await api.confirmar_pdf(caminhoPdf);
  if(caminhoPdf && !capitulo)ciencia.guardarCapa(proj.recentes[0]);
}

function mudarLayout(qual) {
  document.body.dataset.layout = qual;
  for (const b of document.querySelectorAll('[data-a=layout]')) b.setAttribute('aria-pressed', b.dataset.v === qual);
  cm.refresh();
}

function mostrarCorretor(ligado) {
  corretor = ligado;
  const b = $('#corretor');
  b.setAttribute('aria-pressed', ligado);
  b.title = ligado ? 'Desligar o corretor ortográfico (Ctrl+. corrige a palavra)' : 'Ligar o corretor ortográfico';
}

// O cabeçalho do projeto pode usar color-mix em OKLab. O canvas converte
// a cor efetiva para o COLORREF do Windows, sem duplicar a paleta do CSS.
const amostra = document.createElement('canvas');
amostra.width = amostra.height = 1;
const pincel = amostra.getContext('2d', { willReadFrequently: true });
function corWindows(cor) {
  pincel.fillStyle = cor;
  pincel.fillRect(0, 0, 1, 1);
  const [r, g, b] = pincel.getImageData(0, 0, 1, 1).data;
  return r | (g << 8) | (b << 16);
}

let filaBarra = Promise.resolve();
function sincronizarBarra() {
  if (!api || !pincel) return;
  const cabecalho = $('header');
  const estilo = getComputedStyle(cabecalho.hidden ? document.body : cabecalho);
  const fundo = corWindows(estilo.backgroundColor), texto = corWindows(estilo.color);
  filaBarra = filaBarra.then(() => api.barra_titulo(fundo, texto)).catch(console.warn);
}
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', sincronizarBarra);
matchMedia('(forced-colors: active)').addEventListener('change', sincronizarBarra);

function mostrarAparencia({ cor, tema }) {
  Object.assign(document.documentElement.dataset, { cor, tema });
  sincronizarBarra();
  for (const b of document.querySelectorAll('[data-a=cor], [data-a=tema]')) b.setAttribute('aria-pressed', b.dataset.v === String(b.dataset.a === 'cor' ? cor : tema));
}
$('#cores').addEventListener('beforetoggle', e => {
  if (e.newState !== 'open') return;
  const r = [...document.querySelectorAll('[popovertarget=cores]')].find(b => b.offsetParent).getBoundingClientRect();
  Object.assign(e.target.style, { left: Math.max(8, r.right - 292) + 'px', top: r.bottom + 6 + 'px' });
});

// ---------- botões ----------
const acoes = {
  inicio: voltar,
  compilar: () => compilar(),
  automatico: async () => {
    mostrarAuto(await api.automatico(!automatico));
    if (automatico && proj.nome) agendar();
  },
  cor: async b => mostrarAparencia(await api.aparencia(+b.dataset.v)),
  tema: async b => mostrarAparencia(await api.aparencia(null, b.dataset.v)),
  novo: async () => {
    const r = await perguntar({
      titulo: 'Novo projeto', texto: 'Depois escolha a pasta onde ele vai ficar.', amplo: true,
      campos: [{ nome: 'nome', rotulo: 'Nome', exemplo: 'Funções orgânicas' }, { nome: 'modelo', rotulo: 'Modelo', cartoes: true, opcoes: proj.modelos }],
      botoes: [{ acao: 'ok', rotulo: 'Escolher pasta', classe: 'primario' }],
    });
    if (r) await escolher(() => api.novo_projeto(r.nome, r.modelo));
  },
  abrir: () => escolher(() => api.abrir_pasta()),
  importar: () => escolher(() => api.importar_zip()),
  criar: async () => {
    const r = await perguntar({ titulo: 'Novo arquivo', campos: [{ nome: 'nome', rotulo: 'Nome', exemplo: 'capitulo1.tex' }], botoes: [{ acao: 'ok', rotulo: 'Criar', classe: 'primario' }] });
    if (!r) return;
    const nome = caminho(r.nome);
    listar(await api.criar(nome));
    await abrirArquivo(nome);
  },
  adicionar: async () => listar(await api.adicionar()),
  historico: async () => {
    if (!await salvar()) return;
    const versoes = await api.historico(ativo);
    if (!versoes.length) return status('Ainda não há versões antigas deste arquivo');
    const rotulo = v => v.replace(/(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)(?:-\d+)?/, '$3/$2/$1 às $4:$5:$6');
    const escolha = el('select', {}, ...versoes.map(v => el('option', { textContent: rotulo(v), value: v }))), previa = el('pre', { tabIndex: 0 });
    let comparar=false, pedido=0;
    const alternar=el('button',{type:'button',textContent:'Comparar com a atual',className:'comparar'});
    const ver = async () => {
      const id=++pedido;
      const txt=comparar?await api.comparar(ativo,escolha.value,cm.getValue()):await api.versao(ativo, escolha.value);
      if(id!==pedido)return;
      if(!comparar)previa.textContent=txt;
      else previa.replaceChildren(...(txt||'Nenhuma diferença').split('\n').map(l=>el('span',{textContent:l+'\n',className:l.startsWith('+')?'adicao':l.startsWith('-')?'remocao':''})));
    };
    alternar.onclick=tentar(()=>{comparar=!comparar;alternar.textContent=comparar?'Ver versão':'Comparar com a atual';return ver()});
    escolha.onchange = tentar(ver);
    await ver();
    const r = await perguntar({ titulo: `Histórico de ${ativo}`, corpo: [el('label', {}, 'Versão', escolha), alternar, previa], botoes: [{ acao: 'ok', rotulo: 'Restaurar esta versão', classe: 'primario' }], amplo: true });
    if (!r) return;
    const texto = await api.versao(ativo, escolha.value);
    cm.setValue(texto);
    await ultimo;
    await gravarPendente(true);                       // guarda a atual no histórico
    sujo = false;
    agendar();
    status('Versão restaurada');
  },
  layout: b => mudarLayout(b.dataset.v),
  desfazer: () => cm.undo(), refazer: () => cm.redo(),
  negrito: () => envolver('textbf'), italico: () => envolver('textit'),
  corrigir: async () => { if (!await ortografia.corrigir()) status(corretor ? 'Nenhum erro de ortografia no cursor' : 'O corretor está desligado'); },
  corretor: async () => {
    mostrarCorretor(await api.corretor(!corretor));
    await ortografia.conferir();
    status(corretor ? 'Corretor ligado' : 'Corretor desligado');
  },
  buscar: () => { cm.focus(); cm.execCommand('findPersistent'); },
  verpdf: tentar(async () => {
    if (!await salvar()) return;
    if (parcial) return status('Recompile tudo para sincronizar o PDF.');
    const r = await api.ir_para_pdf(ativo, cm.getCursor().line + 1);
    if (document.body.dataset.layout === 'codigo') mudarLayout('dividido');
    abrirLogs(false);
    if (!r || !visor.marcar(r)) status('Recompile para localizar esta linha no PDF');
  }),
  imagem: async b => {
    const trecho = desenhoNoCursor();
    if (!trecho) return status('Ponha o cursor em um \\quimica{}, \\estrutura{}, \\newman{}, \\fischer{}, \\cadeira{}, \\reacao{}, \\mecanismo{}, \\lewis{}, \\chemfig{} ou \\ce{}');
    b.disabled = true;
    try {
      if (!await salvar()) return;
      status('Gerando a imagem…');
      const [png, dpi] = await pngDoPdf(await api.desenho(ativo, trecho));
      status(await api.salvar_imagem(png, dpi, trecho.replace(/^\\\w+\s*(\[[^\]]*\])?/, '')) ? 'Imagem salva' : '');
    } finally { b.disabled = false; }
  },
  versao: () => api.baixar_versao(),
  logs: () => abrirLogs($('#logs').hidden),
  baixar: async () => { if (await api.salvar_pdf(ultimoPdf)) status('PDF salvo'); },
  anterior: () => visor.passo(-1), proxima: () => visor.passo(1),
  menos: () => visor.zoom(1 / 1.2), mais: () => visor.zoom(1.2), ajustar: () => visor.ajustar(),
};

document.addEventListener('click', e => {
  const menu = e.target.closest('#documentos, #sumario');
  if (menu && e.target.closest('button')) menu.hidePopover();
  const b = e.target.closest('[data-a]');
  if (!b) return;

  tentar(acoes[b.dataset.a])(b);
});
document.addEventListener('keydown', e => {
  if (!proj.nome || navegando || !e.ctrlKey || e.altKey || !['s', 'Enter'].includes(e.key) || $('dialog[open]')) return;
  e.preventDefault(); e.stopPropagation();
  if (!e.repeat && !compilando) tentar(compilar)();
}, true);
$('#pagina').onchange = e => { visor.irPagina(parseInt(e.target.value) || 1); e.target.blur(); };

const divisor = $('#divisor');
function largura(px) {
  const total = $('main').clientWidth, livre = total;
  const pct = Math.min(livre - 280, Math.max(260, px)) / total * 100;
  $('main').style.setProperty('--esq', pct + '%');
  divisor.setAttribute('aria-valuenow', Math.round(pct));
  cm.refresh();
}
divisor.onpointerdown = e => divisor.setPointerCapture(e.pointerId);
divisor.onpointermove = e => { if (divisor.hasPointerCapture(e.pointerId)) largura($('main').classList.contains('invertido') ? innerWidth-e.clientX : e.clientX); };
divisor.onkeydown = e => {
  const d = { ArrowLeft: -24, ArrowRight: 24 }[e.key];
  if (d) { e.preventDefault(); largura($('#esquerda').offsetWidth + ($('main').classList.contains('invertido')?-d:d)); }
};

window.addEventListener('focus', tentar(async () => {
  if (navegando || tipo !== 'texto' || conflito || !await api.mudou_fora(ativo)) return;
  if (sujo) await salvar(); else { await recarregar(ativo); agendar(); }
}));

const iniciar = tentar(async () => {
  api = window.pywebview.api;
  const dados=await api.iniciar_editor();
  ciencia=integrar({cm,api,visor,contexto:()=>({ativo,proj,tipo,seq}),abrir:abrirArquivo,ir:irLinha,salvar,listar,status,tentar});
  espaco=await criarEspaco({api,cm,visor,iniciais:dados.preferencias,contexto:()=>({ativo,tipo,proj,compilando,parcial}),
    abrir:abrirArquivo,ir:irLinha,salvar,perguntar,compilar,layout:mudarLayout,status,tentar,
    principal:async rel=>{
      listar(await api.definir_principal(rel));
      await compilar();
    }});

  mudarLayout('dividido');
  mostrarCorretor(dados.corretor);
  mostrarAuto(dados.automatico);
  mostrarAparencia(dados.aparencia);
  quimicos = dados.nomes;
  for (const nome of quimicos) chavesFixas.set(nome, normalizar(nome));
  await carregarProjeto(dados.projeto);
  $('#inicio').inert = false;
  const nova = await api.versao_nova();
  if (nova) {
    $('#versaoNova span').textContent = `Saiu o QuimTex ${nova}.`;
    $('#versaoNova').hidden = false;
  }
});
window.pywebview?.api ? iniciar() : window.addEventListener('pywebviewready', iniciar);
