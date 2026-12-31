// O que as telas compartilham.
export const $ = s => document.querySelector(s);
export const el = (tag, props = {}, ...filhos) => { const e = Object.assign(document.createElement(tag), props); e.append(...filhos); return e; };
export const normalizar = s => s.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '');
export function svg(tipo, atributos = {}, texto = '') {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tipo);
  for (const [nome, valor] of Object.entries(atributos)) e.setAttribute(nome, valor);
  e.textContent = texto;
  return e;
}
// Mostra um cartão ao lado do mouse sem sair da janela.
export function mostrarJunto(cartao, { clientX, clientY }) {
  cartao.hidden = false;
  const { offsetWidth: l, offsetHeight: a } = cartao;
  cartao.style.left = Math.max(6, Math.min(innerWidth - l - 10, clientX + 12)) + 'px';
  cartao.style.top = (clientY + a + 28 < innerHeight ? clientY + 20 : Math.max(5, clientY - a - 14)) + 'px';
}
