// A página inicial dá o tamanho provisório. As demais são lidas quando se aproximam do visor.
import { leitura } from './leitura.js';
import { el } from './util.js';
let pdfjs;
export async function biblioteca() {
  if(!pdfjs) {
    pdfjs=await import('./vendor/pdfjs/pdf.min.mjs');
    pdfjs.GlobalWorkerOptions.workerSrc='./vendor/pdfjs/pdf.worker.min.mjs';
  }
  return pdfjs;
}

export function criarVisor(area, { aoMudar, aoDuploClique, aoFalhar }) {
  let doc, primeira, escala = 1, ajustado = true, folhas = [], versao = 0, montagem = 0;
  let carregando, relogio, quadro;
  const reserva = new Set();
  const leitor = leitura(area, () => pdfjs, n => visor.irPagina(n));
  const areaCanvas = f => f.canvas ? f.canvas.width * f.canvas.height : 0;

  function limpar(f) {
    reserva.delete(f);
    leitor.limpar(f);
    f.controle++;
    f.pendente = false;
    f.tarefa?.cancel();
    f.tarefa = null;
    if (f.canvas) {
      f.canvas.remove();
      f.canvas.width = f.canvas.height = 0;
      f.canvas = null;
    }
    f.pagina?.cleanup();
    f.pagina = null;
  }

  function afastar(f) {
    if (f.pendente || !f.canvas) return limpar(f);
    reserva.add(f);
    while (reserva.size > 2 || [...reserva].reduce((s, item) => s + areaCanvas(item), 0) > 3600000) {
      limpar(reserva.values().next().value);
    }
  }

  let vizinhas = new Set();
  function atualizar() {
    if (!folhas.length) return;
    const inicio = localizar(area.scrollTop - 560).n - 1;
    const fim = localizar(area.scrollTop + area.clientHeight + 560).n;
    const proximas = new Set(folhas.slice(inicio, fim));
    for (const f of vizinhas) if (!proximas.has(f)) afastar(f);
    for (const f of proximas) pintar(f);
    vizinhas = proximas;
    avisar();
  }

  function dimensionar(f, vista) {
    f.style.width = vista.width + 'px';
    f.style.height = vista.height + 'px';
  }

  async function pintar(f) {
    reserva.delete(f);
    if (f.pendente || f.canvas) return;
    const id = ++f.controle;
    f.pendente = true;
    try {
      const pagina = await f.documento.getPage(f.n);
      if (id !== f.controle) return;
      f.pagina = pagina;
      const v = pagina.getViewport({ scale: f.escala });
      dimensionar(f, v);
      const pixel = Math.min(devicePixelRatio, Math.sqrt(8000000 / (v.width * v.height)), 8192 / Math.max(v.width, v.height));
      const viewport = pagina.getViewport({ scale: f.escala * pixel });
      const canvas = f.canvas = Object.assign(document.createElement('canvas'), {
        width: Math.ceil(viewport.width), height: Math.ceil(viewport.height),
      });
      f.prepend(canvas);
      f.tarefa = pagina.render({ canvas, viewport });
      if (id === f.controle) leitor.pintar(f, v, id).catch(e => {
        if (id === f.controle) console.warn('Camada de texto indisponível', e);
      });
      await f.tarefa.promise;
    } catch (erro) {
      if (id === f.controle) {
        limpar(f);
        aoFalhar('Não foi possível exibir a página ' + f.n);
      }
    } finally {
      if (id === f.controle) { f.pendente = false; f.tarefa = null; }
    }
  }

  function localizar(y) {
    let a = 0, b = folhas.length - 1;
    while (a < b) {
      const i = (a + b) >> 1, f = folhas[i];
      if (f.offsetTop + f.offsetHeight > y) b = i;
      else a = i + 1;
    }
    return folhas[a];
  }
  function posicao() {
    const f = localizar(area.scrollTop);
    return f ? { n: f.n, parte: (area.scrollTop - f.offsetTop) / f.offsetHeight } : { n: 1, parte: 0 };
  }
  const atual = () => localizar(area.scrollTop + area.clientHeight / 2)?.n ?? 0;
  const avisar = () => aoMudar({ pagina: atual(), total: folhas.length, zoom: Math.round(escala * 75) });
  const paraLargura = () => Math.min(3, Math.max(.3, (area.clientWidth - 24) / primeira.width));

  function soltar() {
    vizinhas.clear();
    folhas.forEach(limpar);
    folhas = [];
    area.replaceChildren();
  }

  async function montar(pos = posicao()) {
    const minha = ++montagem, z = escala;
    const novas = Array.from({ length: doc.numPages }, (_, i) => {
      const f = Object.assign(document.createElement('div'), {
        className: 'folha', documento: doc, n: i + 1, escala: z, controle: 0,
      });
      dimensionar(f, { width: primeira.width * z, height: primeira.height * z });
      f.ondblclick = ev => {
        const r = f.getBoundingClientRect();
        aoDuploClique(f.n, (ev.clientX - r.left) / z, (ev.clientY - r.top) / z);
      };
      return f;
    });
    const alvo = novas[Math.min(pos.n, novas.length) - 1];
    await Promise.race([pintar(alvo), new Promise(ok => setTimeout(ok, 400))]);
    if (minha !== montagem) return limpar(alvo);
    soltar();
    folhas = novas;
    area.replaceChildren(...folhas);
    area.scrollTop = alvo.offsetTop + pos.parte * alvo.offsetHeight;
    atualizar();
  }

  function mudarZoom(novo) {
    if (!doc || Math.abs(novo - escala) < .005) return;
    escala = novo;
    return montar();
  }
  area.addEventListener('scroll', () => {
    if (!quadro) quadro = requestAnimationFrame(() => { quadro = null; atualizar(); });
  }, { passive: true });
  new ResizeObserver(() => {
    clearTimeout(relogio);
    relogio = setTimeout(() => doc && ajustado && area.clientWidth && mudarZoom(paraLargura()), 150);
  }).observe(area);

  const visor = {
    async capa() {
      if(!doc)return;
      const atual=doc, p=await atual.getPage(1);
      if(atual===doc)return miniatura(p);
    },
    estado() { return doc && area.clientHeight && folhas.length ? { ...posicao(), escala, ajustado } : null; },
    async mostrar(caminho, doInicio, salvo) {
      const id = ++versao;
      carregando?.destroy();
      carregando = null;
      if (!caminho) {
        leitor.trocar(null, true);
        montagem++;
        soltar();
        doc?.loadingTask.destroy();
        doc = null;
        avisar();
        return;
      }
      await biblioteca();
      if(id!==versao)return;
      const tarefa = carregando = pdfjs.getDocument({
        url: new URL(caminho, location.href).href, disableAutoFetch: true, disableStream: true,
        rangeChunkSize: 65536, standardFontDataUrl: './vendor/pdfjs/standard_fonts/',
      });
      try {
        const novo = await tarefa.promise;
        const pagina = await novo.getPage(1);
        if (id !== versao) return;
        carregando = null;
        const anterior = doc;
        leitor.trocar(novo, doInicio);
        doc = novo;
        primeira = pagina.getViewport({ scale: 1 });
        if (doInicio) {
          ajustado = salvo?.ajustado !== false;
          if (!ajustado) escala = Math.min(4, Math.max(.3, Number(salvo.escala) || 1));
        }
        if (ajustado && area.clientWidth) escala = paraLargura();
        await montar(doInicio ? (salvo?.n > 0 ? salvo : { n: 1, parte: 0 }) : undefined);
        leitor.pronto();
        anterior?.loadingTask.destroy();
      } catch (erro) {
        if (id !== versao) return;
        carregando = null;
        tarefa.destroy();
        throw erro;
      }
    },
    zoom(fator) { ajustado = false; return mudarZoom(Math.min(4, Math.max(.3, escala * fator))); },
    ajustar() { ajustado = true; return doc && mudarZoom(paraLargura()); },
    irPagina(n) {
      const f = folhas[Math.min(Math.max(n, 1), folhas.length) - 1];
      if (f) area.scrollTop = f.offsetTop - 12;
      atualizar();
    },
    passo(d) { this.irPagina(atual() + d); },
    marcar({ pagina, x, y, w, h }) {
      const f = folhas[pagina - 1];
      if (!f) return false;
      const m = document.createElement('div');
      m.className = 'marcador';
      Object.assign(m.style, { left: x * escala + 'px', top: (y - h) * escala + 'px', width: w * escala + 'px', height: (h + 2) * escala + 'px' });
      m.onanimationend = () => m.remove();
      f.append(m);
      m.scrollIntoView({ block: 'center' });
      atualizar();
      return true;
    },
  };
  return visor;
}


// Uma página em PNG a 600 dpi, ou menos se passar de 8000 px. Devolve [base64, dpi].
export async function pngDoPdf(dados) {
  const tarefa=(await biblioteca()).getDocument({data:Uint8Array.from(atob(dados),c=>c.charCodeAt(0)),standardFontDataUrl:'./vendor/pdfjs/standard_fonts/'});
  try{
    const pagina=await (await tarefa.promise).getPage(1), v=pagina.getViewport({scale:1});
    const escala=Math.min(600/72,8000/Math.max(v.width,v.height)), viewport=pagina.getViewport({scale:escala});
    const canvas=el('canvas',{width:Math.ceil(viewport.width),height:Math.ceil(viewport.height)});
    await pagina.render({canvas,viewport,intent:'print'}).promise;
    return [canvas.toDataURL('image/png').split(',')[1],escala*72];
  }finally{await tarefa.destroy()}
}
export async function miniatura(pagina) {
  const v=pagina.getViewport({scale:1});
  const viewport=pagina.getViewport({scale:Math.min(210/v.width,290/v.height)});
  const canvas=Object.assign(document.createElement('canvas'),{width:Math.ceil(viewport.width),height:Math.ceil(viewport.height)});
  try{
    await pagina.render({canvas,viewport,intent:'print'}).promise;
    return canvas.toDataURL('image/jpeg',.82);
  }finally{canvas.width=canvas.height=0}
}
