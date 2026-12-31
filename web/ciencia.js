import { $, el, normalizar, mostrarJunto } from './util.js';
import { biblioteca,miniatura } from './visor.js';

export function integrar(ctx) {
  const {api,cm,visor,contexto,abrir,ir,tentar}=ctx;
  const lista=$('#secoes'), filtro=$('#buscarSecao'), alerta=$('#alertaReacao');
  let indice={}, rodada=0, espera, reacoes=[], dadosAtuais, documento;
  const resumo=$('#infoIndice');
  function exibir(){
    const q=normalizar(filtro.value),{ativo}=contexto(), l=cm.getCursor().line+1;
    const todos=indice.secoes||[], aqui=todos.findLast(s=>s.arquivo===ativo && s.linha<=l);
    const itens=todos.filter(s=>normalizar(s.titulo+' '+s.arquivo).includes(q)).map(s=>{
      const b=el('button',{className:'nome',title:s.titulo,onclick:tentar(async()=>{
        if(s.arquivo===contexto().ativo || await abrir(s.arquivo))ir(s.linha);
      })},el('span',{textContent:s.titulo}),el('small',{textContent:s.arquivo+' · '+s.linha}));
      b.style.paddingLeft=(6+Math.max(0,s.nivel-2)*13)+'px';
      return el('li',{className:s===aqui?'ativo':''},b);
    });
    resumo.textContent=(indice.principal||'')+' · '+todos.length+' seções'+(indice.avisos?.length?' · '+indice.avisos.join(' · '):'');
    lista.replaceChildren(...(itens.length?itens:[el('li',{className:'dica',textContent:q?'Nada encontrado.':'Adicione uma seção com \\section{Título}.'})]));
  }
  filtro.oninput=exibir;
  filtro.onkeydown=e=>{if(e.key==='Enter')lista.querySelector('button')?.click()};
  $('#sumario').addEventListener('beforetoggle',e=>{if(e.newState==='open'){filtro.value='';exibir();atualizar(0)}});
  $('#sumario').addEventListener('toggle',e=>{if(e.newState==='open')filtro.focus()});
  function atualizar(ms=240) {
    const id=++rodada;
    clearTimeout(espera);
    const {ativo,proj}=contexto();
    if(dadosAtuais!==proj.recentes[0] || documento!==ativo || !ativo){indice={};reacoes=[];alerta.hidden=true}
    dadosAtuais=proj.recentes[0];documento=ativo;
    if(!ativo || !/\.(tex|bib)$/i.test(ativo))return;
    espera=setTimeout(tentar(async()=>{
      const texto=cm.getValue();
      const limpar=s=>s.replace(/\\%|%[^\n]*|\\begin\{(verbatim\*?|minted|lstlisting|comment)\}[\s\S]*?\\end\{\1\}|\\verb\*?([^\w\s]).*?\2/g,m=>m.replace(/[^\n]/g,' '));
      const chamadas=ativo.endsWith('.bib')?[]:[...limpar(texto).matchAll(/\\(ce|reacao)(?:\[[^\]]*\])?\s*\{([^{}]{1,1800})\}/g)]
        .filter(m=>/->|<=>|→|⇌|↔/.test(m[2])).slice(0,80);
      const [r,validacao]=await Promise.all([api.indice_cientifico(ativo,texto),chamadas.length?api.conferir_reacao(chamadas.map(m=>m[2])):[]]);
      if(id!==rodada)return;
      indice=r||{};
      if($('#sumario').matches(':popover-open'))exibir();
      reacoes=chamadas.map((m,i)=>({cmd:m[1],texto:m[2],linha:cm.posFromIndex(m.index).line,inicio:m.index+m[0].indexOf('{')+1,...validacao[i]}));
      const avisos=reacoes.filter(r=>r.erro || r.etapas.some(e=>!e.ok));
      alerta.hidden=!avisos.length;
      alerta.textContent='⚠ '+avisos.length;
      alerta.title=avisos.map(a=>'Linha '+(a.linha+1)+' · '+(a.erro||'Confira os átomos e a carga')).join('\n');
    }),ms);
  }
  cm.on('change',(_,m)=>{
    // Texto corrido em uma única linha não altera o índice, salvo quando há comandos.
    if(!reacoes.length && m.origin!== 'setValue' && m.text.length===1 && m.removed.length===1 &&
       !/\.bib$/i.test(contexto().ativo) && !/[\\%{}]/.test(cm.getLine(m.from.line)+m.removed[0]))return;
    atualizar(640);
  });
  const abrirPainel=tentar(async()=>{
    if(!contexto().ativo || $('dialog[open]'))return;
    const {bancada}=await import('./bancada.js');
    await bancada(ctx,reacoes);
  });
  $('#ciencia').onclick=abrirPainel;
  document.addEventListener('keydown',e=>{
    if(!contexto().ativo||!e.ctrlKey||!e.shiftKey||$('dialog[open]'))return;
    if(e.code==='KeyO'){e.preventDefault();$('#indice').click()}
    if(e.code==='KeyL'){e.preventDefault();abrirPainel()}
  },true);
  matematica(cm,contexto);
  let fila=Promise.resolve(),numero=0;
  function enfileirar(botao){
    fila=fila.then(()=>carregarCapa(botao)).catch(e=>console.warn('Capa indisponível',e));
  }
  const observer=new IntersectionObserver(eventos=>{
    for(const e of eventos)if(e.isIntersecting){
      observer.unobserve(e.target);
      enfileirar(e.target);
    }
  },{root:$('#inicio'),rootMargin:'90px'});
  async function carregarCapa(botao){
    if(!botao.isConnected || contexto().proj.nome)return;
    const pasta=botao.title;
    const r=await api.capa_projeto(pasta);
    if(!r||!botao.isConnected||contexto().proj.nome)return;
    let img=r.img;
    if(!img && r.pdf){
      const pdf=await biblioteca();
      const tarefa=pdf.getDocument({data:Uint8Array.from(atob(r.pdf),c=>c.charCodeAt(0)),standardFontDataUrl:'./vendor/pdfjs/standard_fonts/'});
      try{
        img=await miniatura(await (await tarefa.promise).getPage(1));
        await api.capa_projeto(pasta,img);
      }finally{await tarefa.destroy()}
    }
    if(img && botao.isConnected){
      const capa=el('img',{className:'qtCapa',src:img,alt:'',title:'Primeira página'});
      botao.firstElementChild.replaceWith(capa);
    }
  }
  function guardarCapa(pasta){
    const id=++numero;
    visor.capa().then(img=>{
      if(img && numero===id && pasta===contexto().proj.recentes[0] && contexto().proj.nome)return api.capa_projeto(pasta,img);
    }).catch(e=>{if(contexto().proj.nome)console.warn('Miniatura indisponível',e)});
  }
  return {indice:()=>indice,atualizar,guardarCapa,capa:(b,pasta,i)=>{b.title=pasta;if(i<3)enfileirar(b);else observer.observe(b)},limpar:()=>observer.disconnect()};
}

let katex;
function carregarKatex(){
  return katex??=Promise.all(['css','js'].map(ext=>new Promise((ok,erro)=>{
    const url='./vendor/katex/katex.min.'+ext;
    const item=ext==='js'?el('script',{src:url}):el('link',{href:url,rel:'stylesheet'});
    item.onload=ok;item.onerror=erro;document.head.append(item);
  })));
}
function matematica(cm,contexto){
  const caixa=cm.getWrapperElement(), aviso=$('#matematica');
  let espera,alvo,token=0;
  function limpar(){clearTimeout(espera);alvo=null;token++;aviso.hidden=true}
  function procurar(pos){
    const base=Math.max(0,pos.line-12),fim=Math.min(cm.lastLine(),pos.line+12);
    const texto=cm.getRange({line:base,ch:0},{line:fim}).replace(/\\%|%[^\n]*|\\\$/g,m=>m.replace(/./g,' '));
    const i=cm.indexFromPos(pos)-cm.indexFromPos({line:base,ch:0});
    const padrao=/\$\$([\s\S]*?)\$\$|\\\[([\s\S]*?)\\\]|\\\(([\s\S]*?)\\\)|\\begin\{(equation\*?|align\*?|gather\*?)\}([\s\S]*?)\\end\{\4\}|\$([^$\n]+?)\$/g;
    for(const m of texto.matchAll(padrao)){
      if(i<m.index||i>=m.index+m[0].length)continue;
      const conteudo=cm.getRange(cm.posFromIndex(cm.indexFromPos({line:base,ch:0})+m.index),cm.posFromIndex(cm.indexFromPos({line:base,ch:0})+m.index+m[0].length));
      const original=new RegExp(padrao.source).exec(conteudo)||m;
      let s=original[1]??original[2]??original[3]??original[5]??original[6];
      if(s.length>2500)return;
      s=s.replace(/\\label\{[^{}]*\}/g,'');
      if(m[4]?.startsWith('align'))s='\\begin{aligned}'+s+'\\end{aligned}';
      if(m[4]?.startsWith('gather'))s='\\begin{gathered}'+s+'\\end{gathered}';
      return s;
    }
  }
  caixa.addEventListener('mousemove',e=>{
    if(!/\.tex$/i.test(contexto().ativo))return;
    const p=cm.coordsChar({left:e.clientX,top:e.clientY},'window');
    const chave=p.line+':'+p.ch;
    if(alvo===chave)return;
    limpar();alvo=chave;
    const id=token;
    espera=setTimeout(async()=>{
      const s=procurar(p);
      if(!s)return;
      try{
        await carregarKatex();
        if(token!==id)return;
        window.katex.render(s,aviso,{trust:false,throwOnError:true,displayMode:true,maxExpand:400,maxSize:10,strict:'ignore'});
      }catch{
        if(token!==id)return;
        aviso.textContent='Prévia indisponível para esta expressão. Confira o PDF.';
      }
      mostrarJunto(aviso,e);
    },340);
  });
  caixa.addEventListener('mouseleave',limpar);
  cm.on('change',limpar);cm.on('scroll',limpar);
  caixa.addEventListener('keydown',limpar);
}

