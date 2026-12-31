// Cartões que apontam para as partes da tela na primeira abertura. Opções → Ver tutorial os mostra de novo.
import { $, el } from './util.js';

const PASSOS = {
  inicio: [
    ['[data-a=novo]', 'Comece por aqui', 'Clique em Novo projeto, dê um nome e escolha um modelo: apostila, prova, lista ou relatório. O projeto é uma pasta comum no seu computador.'],
  ],
  editor: [
    ['#codigo', 'Escreva à esquerda', 'Digite \\ para ver os comandos. Tab aceita a sugestão e Enter quebra a linha. Tudo é salvo sozinho.'],
    ['#compilar', 'Veja o PDF à direita', 'Clique em Recompilar ou aperte Ctrl+Enter. Com Auto ligado, o PDF se atualiza quando você para de digitar.'],
    ['#maisSimbolos', 'Desenhe moléculas', 'Escreva \\quimica{benzeno} e recompile: a estrutura aparece no PDF. Aqui ficam os outros comandos prontos, como reações, mecanismos e projeções.'],
    ['#ciencia', 'Confira e consulte', 'Verifique reações, gire moléculas em 3D, cadastre referências e faça tabelas e gráficos.'],
    ['#botaoLogs', 'Se algo der errado', 'O botão Erros explica o problema e leva à linha dele. O último PDF que funcionou continua na tela.'],
    ['#ferramentas', 'O resto fica em Opções', 'Exporte o projeto, mude a fonte ou veja este tutorial de novo.'],
  ],
};

export function criarTutorial(pref, gravar) {
  const cartao = $('#tutorial');
  let passos = [], n = 0, tela;
  const alvo = () => $(passos[n][0]);

  function posicionar() {
    if (!cartao.matches(':popover-open')) return;
    const r = alvo().getBoundingClientRect(), { offsetWidth: l, offsetHeight: a } = cartao;
    const abaixo = r.bottom + 12 + a < innerHeight;
    cartao.style.left = Math.max(8, Math.min(innerWidth - l - 8, r.left)) + 'px';
    cartao.style.top = (abaixo ? r.bottom + 12 : Math.max(8, r.top + (r.height - a) / 2)) + 'px';
  }
  function mostrar(i) {
    alvo().classList.remove('apontado');
    n = i;
    alvo().classList.add('apontado');
    const [, titulo, texto] = passos[n], ultimo = n === passos.length - 1;
    const seguir = el('button', { className: 'primario', textContent: ultimo ? 'Entendi' : 'Próximo', onclick: () => ultimo ? cartao.hidePopover() : mostrar(n + 1) });
    cartao.replaceChildren(el('h2', { id: 'tituloTutorial', textContent: titulo }), el('p', { textContent: texto }),
      el('div', { className: 'fim' }, el('span', { className: 'fraco', textContent: passos.length > 1 ? `${n + 1} de ${passos.length}` : '' }), el('span', { className: 'mola' }),
        ...(ultimo ? [] : [el('button', { textContent: 'Pular', onclick: () => cartao.hidePopover() })]),
        ...(n ? [el('button', { textContent: 'Voltar', onclick: () => mostrar(n - 1) })] : []), seguir));
    cartao.showPopover();
    posicionar();
    seguir.focus();
  }
  // Fechar de qualquer jeito (Entendi, Pular, Esc ou abrir um projeto) conta como visto.
  cartao.addEventListener('toggle', e => {
    if (e.newState === 'open') return;
    document.querySelector('.apontado')?.classList.remove('apontado');
    pref.tutorial = { ...pref.tutorial, [tela]: true };
    gravar();
  });
  cartao.onkeydown = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cartao.hidePopover(); } };
  window.addEventListener('resize', posicionar);

  return (qual, denovo) => {
    if (cartao.matches(':popover-open') || (pref.tutorial?.[qual] && !denovo)) return;
    const visiveis = PASSOS[qual].filter(([s]) => $(s).offsetParent);          // sem .tex aberto não há faixa de símbolos
    if (!visiveis.length) return;
    [passos, n, tela] = [visiveis, 0, qual];
    mostrar(0);
  };
}
