import { $, el, normalizar, svg, mostrarJunto } from './util.js';
import { montarTabela } from './tabela.js';

function desenho({pontos, ligacoes}) {
  const itens = [];
  const xs=pontos.map(a=>a[1]*55), ys=pontos.map(a=>-a[2]*55);
  const minimoX=Math.min(...xs), minimoY=Math.min(...ys);
  const viewBox=[minimoX-36,minimoY-22,Math.max(...xs)-minimoX+72, Math.max(...ys)-minimoY+44].join(' ');
  for(const [a,b,ordem] of ligacoes) {
    const ang=Math.atan2(ys[b]-ys[a],xs[b]-xs[a]);
    for(let d=1-ordem;d<ordem;d+=2) {
      const x=d*2.5*Math.sin(ang),y=-d*2.5*Math.cos(ang);
      itens.push(svg('line',{x1:xs[a]+x,y1:ys[a]+y,x2:xs[b]+x,y2:ys[b]+y,stroke:'currentColor','stroke-width':2}));
    }
  }
  const cores={O:'#cb3a4e', N:'#256bc7', Cl:'#148752', F:'#148752'};
  pontos.forEach(([sim,,,carga,h],i)=>{
    if(sim==='C' && pontos.length>1 && !carga)return;
    const label=sim+(h?'H'+(h>1?String.fromCodePoint(8320+h):''):'')+
      (carga ? (Math.abs(carga)>1?Math.abs(carga):'')+(carga>0?'+':'−'):'');
    const w=label.length*11+4;
    itens.push(svg('rect',{x:xs[i]-w/2,y:ys[i]-11,width:w,height:22,fill:'white'}),
      svg('text',{x:xs[i],y:ys[i]+6,fill:cores[sim]||'currentColor','text-anchor':'middle','font-size':17,'font-weight':650,stroke:'none'},label));
  });
  const s=svg('svg',{viewBox});
  s.append(...itens);
  return s;
}

export function laboratorio(cm, api, podeInserir) {
  const dlg=$('#periodica'), grade=$('#gradePeriodica'), busca=$('#acharElemento'), detalhe=$('#detalheElemento');
  const ficha=$('#molecula');
  let dados, selecionado, espera, alvo;
  montarTabela(grade,1);
  function selecionar(s) {
    selecionado=s;
    const [nome,z,m]=dados[s];
    detalhe.textContent=s+'  ·  '+nome+'  ·  Z = '+z+'  ·  '+m.toLocaleString('pt-BR',{maximumFractionDigits:4})+' u';
    for(const b of grade.children) b.setAttribute('aria-pressed',b.dataset.elemento===s);
  }
  function filtrar() {
    const filtro=normalizar(busca.value.trim());
    let primeiro;
    for(const b of grade.children) {
      const s=b.dataset.elemento, [nome,z]=dados[s];
      const sim=!filtro || normalizar(nome).includes(filtro) || s.toLowerCase().startsWith(filtro) || String(z)===filtro;
      b.classList.toggle('atenuado',!sim);
      if(sim && (!primeiro || s.toLowerCase()===filtro)) primeiro=s;
    }
    if(primeiro) selecionar(primeiro);
    else {selecionado=null;detalhe.textContent='Nenhum elemento encontrado.'}
  }
  busca.oninput=filtrar;
  async function abrir(s='C') {
    dados ??= await api.elementos();
    for(const b of grade.children) {
      b.title=dados[b.dataset.elemento][0];
      b.onclick=()=>selecionar(b.dataset.elemento);
    }
    busca.value='';
    filtrar();
    selecionar(s);
    $('#inserirElemento').hidden=!podeInserir();
    dlg.showModal();
    busca.focus();
  }
  for(const b of $('#tabela').children) b.onclick=()=>abrir(b.dataset.elemento);
  $('#tabela').removeAttribute('aria-hidden');
  for(const b of document.querySelectorAll('.abrirTabela')) b.onclick=()=>{
    $('#opcoes').hidePopover();
    return abrir();
  };
  $('#fecharTabela').onclick=()=>dlg.close();
  $('#inserirElemento').onclick=()=>{
    if(!selecionado)return;
    const pos=cm.getCursor('from');
    const ce=/\\ce\{[^}]*$/.test(cm.getLine(pos.line).slice(0,pos.ch));
    dlg.close();
    cm.replaceSelection(ce?selecionado:'\\ce{'+selecionado+'}');
    cm.focus();
  };

  const ocultar=()=>{clearTimeout(espera);alvo=null;ficha.hidden=true};
  const caixa=cm.getWrapperElement();
  const cache=new Map();

    caixa.addEventListener('mousemove',e=>{
      if(!podeInserir())return;
      const pos=cm.coordsChar({left:e.clientX,top:e.clientY},'window');
      const linha=cm.getLine(pos.line) || "";
      const m=[...linha.matchAll(/\\(?:quimica|lewis)\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}/g)]
        .find(m=>m.index<=pos.ch && pos.ch<m.index+m[0].length);
      if(!m) return ocultar();
      const nome=m[1].trim();
      if(!nome || alvo===nome)return;
      ocultar();
      alvo=nome;
      espera=setTimeout(async()=>{
        try {
          const r=cache.get(nome) ?? await api.molecula(nome);
          if(!r || nome!==alvo)return;
          if(cache.size>80)cache.delete(cache.keys().next().value);
          cache.set(nome,r);
          ficha.replaceChildren(el('strong',{textContent:nome}),desenho(r),r.formula+'  ·  '+r.massa);
          mostrarJunto(ficha,e);
        } catch { ocultar(); }
      },420);
    });

    caixa.addEventListener('mouseleave',ocultar);
    cm.on('scroll',ocultar);
    cm.on('change',ocultar);
}

