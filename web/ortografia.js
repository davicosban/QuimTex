// Sublinha palavras fora do dicionário e oferece correções. Ignora comandos, fórmulas, comentários e o preâmbulo.
const ARG = String.raw`(?:\s*\[[^\]]*\])?\{(?:[^{}]|\{[^{}]*\})*\}`;
const IGNORAR = new RegExp([
  String.raw`\\begin\{(?<amb>verbatim\*?|lstlisting|equation\*?|align\*?|gather\*?|multline\*?|eqnarray\*?|displaymath|math|tikzpicture)\}[\s\S]*?\\end\{\k<amb>\}`,
  String.raw`\\verb\*?(?<d>[^a-zA-Z\s*]).*?\k<d>`,
  String.raw`\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)`,
  String.raw`\\begin\{[^}]*\}(?:\[[^\]]*\])?(?:\{[^{}]*\})*|\\end\{[^}]*\}`,
  String.raw`\\(?:setlength|addtolength|definecolor|hypersetup|setcounter|(?:re|provide)?newcommand|DeclareMathOperator)\*?(?:${ARG}|\\[a-zA-Z]+){1,3}`,
  String.raw`\\(?:label|(?:eq|page|auto|c|C)?ref|cite[a-z]*|bibliography(?:style)?|bibitem|input|include|includegraphics|usepackage|documentclass|url|href|hspace|vspace|textcolor|color|pagestyle|thispagestyle|quimica|estrutura|distribuicao|newman|fischer|cadeira|mecanismo|formula|massa|iupac|funcao|condensada|percentual|lewis|balancear|reacao|chemfig|setchemfig|ce|pu|chemname|arrow|ensuremath)\*?${ARG}`,
  String.raw`\p{L}*(?:\\["'\x60^~=.]\{?\\?\p{L}\}?|\\c\{\p{L}\})(?:\p{L}|\\["'\x60^~=.]\{?\\?\p{L}\}?|\\c\{\p{L}\})*`,       // acento à moda antiga: qu\'imica
  String.raw`\\[a-zA-Z@]+\*?(?:\[[^\]\n]*\])?|\\\\(?:\[[^\]\n]*\])?|\\[\s\S]`,
  String.raw`%.*`,
  String.raw`\$\$[\s\S]*?\$\$|\$(?:[^$\\\n]|\\[\s\S]|\n(?!\s*\n))*\$`,
  String.raw`(?:https?://|www\.)\S+|\S+@\S+`,
].join('|'), 'gu');
const apagar = s => s.replace(/[^\n]/g, ' ');

export function limpar(texto) {
  const doc = texto.search(/^[^%\n]*\\begin\{document\}/m);
  if (doc > 0) {                                           // do preâmbulo, só o título interessa
    let pre = '', fim = 0;
    for (const m of texto.slice(0, doc).matchAll(/\\title\{([^{}]*)\}/g)) {
      pre += apagar(texto.slice(fim, m.index + 7)) + m[1];
      fim = m.index + 7 + m[1].length;
    }
    texto = pre + apagar(texto.slice(fim, doc)) + texto.slice(doc);
  }
  return texto.replace(IGNORAR, apagar);
}

// Sigla, fórmula e unidade (NaCl, pH, 2cm) ficam de fora.
export const palavras = linha => [...linha.matchAll(/(?<![\p{L}\d_])\p{L}\p{Ll}+(?:-\p{L}\p{Ll}*)*(?![\p{L}\d_])/gu)].map(m => ({ p: m[0], ch: m.index }));

export function criarOrtografia(cm, menu, { chamar, ligada, tentar }) {
  const certa = new Map();                                 // palavra -> true/false
  const marcas = new Set(), alteradas = new Set();
  let linhas = [], originais = [], relogio, rodada = 0, adiada = null, completo = true;

  const conferir = tentar(async (digitando = false) => {
    clearTimeout(relogio);
    const minha = ++rodada;
    const tudo = completo || !digitando || !ligada();
    let analisar;
    if (tudo) {
      const bruto = ligada() ? cm.getValue() : '';
      originais = bruto.split('\n');
      linhas = limpar(bruto).split('\n');
      analisar = linhas.map((_, i) => i);
    } else {
      analisar = [...alteradas];
      for (const i of analisar) originais[i] = linhas[i] = cm.getLine(i);
    }
    const listas = analisar.map(i => palavras(linhas[i]));
    const novas = [...new Set(listas.flat().map(x => x.p))].filter(p => !certa.has(p));
    if (novas.length) {
      const ruins = new Set(await chamar('erradas', novas));
      novas.forEach(p => certa.set(p, !ruins.has(p)));
    }
    if (minha !== rodada) return;
    const c = cm.getCursor();
    adiada = null;
    cm.operation(() => {
      for (const marca of marcas) {
        const onde = marca.find();
        if (tudo || !onde || alteradas.has(onde.from.line)) { marca.clear(); marcas.delete(marca); }
      }
      listas.forEach((lista, i) => lista.forEach(({ p, ch }) => {
        const line = analisar[i];
        if (certa.get(p) !== false || marcas.size >= 2000) return;
        if (digitando && c.line === line && c.ch === ch + p.length) { adiada = line; return; }
        marcas.add(cm.markText({ line, ch }, { line, ch: ch + p.length }, { className: 'palavra-errada' }));
      }));
    });
    completo = false;
    alteradas.clear();
  });
  const agendar = digitando => { clearTimeout(relogio); relogio = setTimeout(conferir, 400, digitando); };
  function marcar(i) {
    // Recalcula o contexto inteiro se houver marcação ou mudança estrutural.
    const texto = cm.getLine(i);
    if (texto == null || !linhas[i]?.trim() || originais[i] !== linhas[i] || /[\\%{}$:@_~^]/.test(texto)) completo = true;
    else alteradas.add(i);
  }
  cm.on('change', (_, m) => {
    rodada++;
    if (m.origin === 'setValue') { completo = true; clearTimeout(relogio); return; }
    if (m.text.length > 1 || m.removed.length > 1) completo = true;
    else marcar(m.from.line);
    agendar(true);
  });
  cm.on('cursorActivity', () => { if (adiada !== null) { marcar(adiada); agendar(true); } });

  const corrigir = async (pos = cm.getCursor()) => {
    const marca = cm.findMarksAt(pos).find(m => marcas.has(m)), onde = marca?.find();
    if (!onde) return false;
    const palavra = cm.getRange(onde.from, onde.to), lista = await chamar('sugestoes', palavra);
    const botao = (texto, f) => Object.assign(document.createElement('button'), { textContent: texto, onclick: tentar(async () => { menu.hidePopover(); await f(); cm.focus(); }) });
    const trocar = nova => () => {
      const o = marca.find();
      if (o && cm.getRange(o.from, o.to) === palavra) cm.replaceRange(nova, o.from, o.to);
    };
    menu.replaceChildren(
      ...(lista.length ? lista.map(s => botao(s, trocar(s))) : [Object.assign(document.createElement('p'), { textContent: 'Sem sugestões' })]),
      botao(`Aprender “${palavra}”`, async () => { await chamar('aprender', palavra); certa.clear(); await conferir(); }));
    menu.showPopover();
    const { left, top, bottom } = cm.charCoords(onde.from, 'window'), { offsetWidth: w, offsetHeight: h } = menu;
    menu.style.left = Math.max(4, Math.min(left, innerWidth - w - 4)) + 'px';
    menu.style.top = (bottom + 4 + h > innerHeight ? Math.max(4, top - h - 4) : bottom + 4) + 'px';
    menu.querySelector('button').focus();
    return true;
  };
  cm.on('contextmenu', (_, e) => {
    const pos = cm.coordsChar({ left: e.clientX, top: e.clientY }, 'window');
    if (!cm.findMarksAt(pos).some(m => marcas.has(m))) return;
    e.preventDefault();
    tentar(corrigir)(pos);
  });
  menu.onkeydown = e => {
    const passo = { ArrowDown: 1, ArrowUp: -1 }[e.key], b = [...menu.querySelectorAll('button')];
    if (passo) { e.preventDefault(); b.at((b.indexOf(document.activeElement) + passo) % b.length).focus(); }
  };
  return { conferir, corrigir };
}
