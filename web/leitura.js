// A camada de texto acompanha o mesmo conjunto de páginas que o visor desenha.
import { $ } from './util.js';
const normal = s => s.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();

export function leitura(area, pdfjs, ir) {
  const busca = $('#buscaPdf'), termo = $('#termoPdf'), mini = $('#miniaturas');
  let doc, rodada = 0, atraso, resultados = [], indice = -1, anteriores = new Map();
  let observador;
  const paginas = new Map();

  function abrir() {
    if (!doc) return;
    $('#logs').hidden = true;
    $('#botaoLogs').setAttribute('aria-expanded','false');
    busca.hidden = false;
    termo.focus();
    termo.select();
  }
  function fechar() {
    rodada++;
    clearTimeout(atraso);
    termo.value = '';
    resultados = [];
    indice = -1;
    busca.hidden = true;
    destacar();
    area.focus();
  }
  function destacar(rolar = false) {
    const aceso = resultados[indice];
    $('#contagemPdf').textContent = resultados.length ? (indice + 1) + ' / ' + resultados.length : termo.value ? 'Sem resultados' : '';
    for (const [n, f] of paginas) {
      const spans = f.camada.textDivs;
      for (const span of spans) span.classList.remove('achado','escolhido');
      for (const item of resultados) {
        if (item.n !== n) continue;
        for (let j=item.de; j<=item.ate; j++) spans[j]?.classList.add(item===aceso ? 'escolhido' : 'achado');
        if (rolar && item === aceso) spans[item.de]?.scrollIntoView({block:'center',inline:'nearest'});
      }
    }
  }
  function passo(d) {
    if (!resultados.length) return;
    indice = (indice+d+resultados.length)%resultados.length;
    const n = resultados[indice].n;
    ir(n);
    destacar(true);
  }
  async function procurar() {
    const id=++rodada, chave=normal(termo.value.trim()).replace(/\s+/g,' ');
    resultados=[]; indice=-1;
    destacar();
    if (!doc || !chave) return;
    $('#contagemPdf').textContent='Buscando…';
    try {
      const lista=[];
      for (let n=1;n<=doc.numPages;n++) {
        if(id!==rodada) return;
        let itens=paginas.get(n)?.itens;
        if(!itens) {
          const p=await doc.getPage(n);
          if(id!==rodada) return;
          itens=(await p.getTextContent()).items.filter(x=>x.str!==undefined);
          if(!paginas.has(n)) p.cleanup();
        }
        let texto='';
        const fins=itens.map(item=>{
          texto+=(normal(item.str)+(item.hasEOL?' ':'')).replace(/\s+/g,' ');
          return texto.length;
        });
        let j=0;
        for(let pos=texto.indexOf(chave);pos>=0;pos=texto.indexOf(chave,pos+chave.length)){
          while(fins[j]<=pos) j++;
          const de=j;
          while(fins[j]<pos+chave.length) j++;
          lista.push({n,de,ate:j});
        }
      }
      if(id!==rodada) return;
      resultados=lista;
      if(lista.length) passo(1); else destacar();
    } catch(e) { if(id===rodada) $('#contagemPdf').textContent='Falha na busca'; }
  }
  termo.oninput=()=>{rodada++;clearTimeout(atraso);atraso=setTimeout(procurar,240)};
  termo.onkeydown=e=>{
    if(e.key==='Escape') fechar();
    if(e.key==='Enter'){e.preventDefault();if(indice<0){clearTimeout(atraso);procurar()}else passo(e.shiftKey?-1:1)}
  };
  $('#anteriorBusca').onclick=()=>passo(-1);
  $('#proximaBusca').onclick=()=>passo(1);
  $('#fecharBusca').onclick=fechar;
  $('#buscarPdf').onclick=abrir;
  document.addEventListener('keydown',e=>{
    if(e.ctrlKey && e.key.toLowerCase()==='f' && doc &&
       (document.body.dataset.layout==='pdf' || $('#direita').contains(document.activeElement))) {
      e.preventDefault();abrir();
    }
  });
  function miniaturas() {
    observador?.disconnect();
    mini.replaceChildren();
    if (mini.hidden || !doc) return;
    const atual=doc;
    function renderizar(entradas) {
      for (const {target:b,isIntersecting} of entradas) {
        if (b.visivel === isIntersecting) continue;
        b.tarefa?.cancel();
        b.replaceChildren();
        b.visivel=isIntersecting;
        if(!isIntersecting)continue;
        atual.getPage(+b.value).then(p=>{
          if(!b.visivel || !b.isConnected || atual!==doc)return;
          const v=p.getViewport({scale:1}), viewport=p.getViewport({scale:Math.min(156/v.width,202/v.height)});
          const canvas=document.createElement('canvas');
          canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height);
          b.append(canvas);
          b.tarefa=p.render({canvas,viewport});
          return b.tarefa.promise;
        }).catch(()=>{});
      }
    }
    observador=new IntersectionObserver(renderizar,{root:mini,rootMargin:'160px'});
    for(let n=1;n<=doc.numPages;n++){
      const b=document.createElement('button');
      b.value=n;b.setAttribute('aria-label','Página '+n);
      b.onclick=()=>ir(n);
      mini.append(b); observador.observe(b);
      if(n<=3)renderizar([{target:b,isIntersecting:true}]);
    }
  }
  $('#verMini').onclick=()=>{
    mini.hidden=!mini.hidden;
    $('#verMini').setAttribute('aria-pressed',!mini.hidden);
    miniaturas();
    mini.children[Number($('#pagina').value)-1]?.scrollIntoView({block:'nearest'});
  };
  return {
    trocar(novo,inicio) {
      rodada++;clearTimeout(atraso);
      anteriores=new Map();
      if(!inicio && novo && doc) for(const [n,f] of paginas) anteriores.set(n,new Set(f.itens.map(x=>x.str)));
      doc=novo;resultados=[];indice=-1;
      if(!doc){mini.hidden=busca.hidden=true;termo.value='';$('#verMini').setAttribute('aria-pressed',false)}
      miniaturas();
    },
    pronto(){if(!busca.hidden && termo.value) procurar()},
    limpar(f) {
      if(paginas.get(f.n)===f) paginas.delete(f.n);
      f.camada?.cancel();
      f.camada=null;f.itens=null;
      f.querySelector('.textoPdf')?.remove();
    },
    async pintar(f,v,id) {
      const dados=await f.pagina.getTextContent();
      if(id!==f.controle)return;
      const div=document.createElement('div');
      div.className='textoPdf';
      div.style.setProperty('--total-scale-factor',v.scale);
      f.append(div);
      f.camada=new (pdfjs().TextLayer)({textContentSource:dados,container:div,viewport:v});
      await f.camada.render();
      if(id!==f.controle)return;
      f.itens=dados.items.filter(x=>x.str!==undefined);
      paginas.set(f.n,f);
      const antes=anteriores.get(f.n);
      if(antes){
        anteriores.delete(f.n);
        f.itens.forEach((item,j)=>{
          if(item.str.trim() && !antes.has(item.str)) f.camada.textDivs[j]?.classList.add('trechoNovo');
        });
      }
      if(resultados.length) destacar(resultados[indice]?.n===f.n);
    }
  };
}

