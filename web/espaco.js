// Preferências comuns e posições de leitura específicas de cada projeto.
import { $ } from './util.js';
import { laboratorio } from './laboratorio.js';
import { revisao } from './revisao.js';
import { criarSimbolos } from './simbolos.js';
import { criarTutorial } from './tutorial.js';

export async function criarEspaco({api,iniciais,cm,visor,contexto,abrir,ir,salvar,perguntar,compilar,principal,layout,status,tentar}) {
  const op=$('#opcoes'), abas=$('#abas');
  let pref={fonte:'Cascadia Code',tam:14,altura:'1.6',favoritos:[],...iniciais};
  const gravar=tentar(()=>api.preferencias(pref));
  criarSimbolos(cm,pref,gravar);
  const tutorial=criarTutorial(pref,gravar);
  $('#verTutorial').onclick=()=>{op.hidePopover();tutorial('editor',true)};
  revisao(cm,()=>contexto().ativo,ir);
  laboratorio(cm,api,()=>contexto().tipo==='texto' && /\.tex$/i.test(contexto().ativo));
  let chave, sessao={}, timer, pronto=false;
  const historicos=new Map();

  function guardarCursor() {
    const {ativo,tipo}=contexto();
    if(!ativo || tipo!=='texto' || !chave)return;
    sessao.posicoes[ativo]={cursor:cm.getCursor(),top:cm.getScrollInfo().top};
  }
  async function memorizar() {
    clearTimeout(timer);
    if(!pronto || !chave)return;
    guardarCursor();
    sessao.ativo=contexto().ativo;
    if (!contexto().parcial && visor.estado()) sessao.pdf=visor.estado();
    await api.sessao(chave,sessao);
  }
  function agendar(){
    clearTimeout(timer);
    if(pronto)timer=setTimeout(tentar(memorizar),400);
  }
  cm.on('cursorActivity',agendar);
  cm.on('scroll',agendar);
  $('#pdf').addEventListener('scroll',agendar,{passive:true});
  function desenhar() {
    const {ativo}=contexto();
    abas.hidden=sessao.abas.length<2;
    abas.replaceChildren();
    for(const rel of sessao.abas){
      const item=document.createElement('div'), selecionar=document.createElement('button'), fechar=document.createElement('button');
      selecionar.textContent=rel;
      selecionar.title=rel;
      selecionar.setAttribute('aria-current',rel===ativo);
      selecionar.onclick=tentar(()=>rel!==ativo && abrir(rel));
      fechar.textContent='×';
      fechar.setAttribute('aria-label','Fechar '+rel);
      fechar.onclick=tentar(async()=>{
        if(ativo===rel){
          const outra=sessao.abas.find(n=>n!==rel);
          if(!outra || !await abrir(outra))return;
        }
        sessao.abas=sessao.abas.filter(n=>n!==rel);
        historicos.delete(rel);
        desenhar();agendar();
      });
      item.append(selecionar,fechar);abas.append(item);
    }
    abas.querySelector('[aria-current=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
  }
  function aplicarPreferencias() {
    const e=cm.getWrapperElement();
    e.style.fontFamily='"'+pref.fonte+'", Consolas, monospace';
    e.style.fontSize=pref.tam+'px';
    e.style.lineHeight=pref.altura;
    $('main').classList.toggle('invertido',!!pref.inverter);
    $('#inverter').setAttribute('aria-pressed',!!pref.inverter);
    $('#noite').setAttribute('aria-pressed',!!pref.noite);
    $('#direita').classList.toggle('noturno',!!pref.noite);
    cm.refresh();
  }
  for(const k of ['fonte','tam','altura']){
    const campo=$('#'+k);
    campo.value=pref[k];
    campo.onchange=tentar(async()=>{
      pref[k]=k==='tam'?Math.max(11,Math.min(28,Math.round(+campo.value||14))):campo.value;
      campo.value=pref[k];aplicarPreferencias();await gravar();
    });
  }
  for(const k of ['inverter','noite'])$('#'+k).onclick=tentar(async()=>{
    pref[k]=!pref[k];aplicarPreferencias();await gravar();
  });
  aplicarPreferencias();
  let anterior;
  function foco(usar) {
    op.hidePopover();
    if(usar)$('#buscaPdf').hidden=true;
    if(usar)anterior=document.body.dataset.layout;
    document.body.classList.toggle('foco',usar);
    $('#sairFoco').hidden=!usar;
    layout(usar?(anterior==='pdf'?'pdf':'codigo'):anterior);
    if(document.body.dataset.layout!=='pdf')cm.focus();
  }
  $('#focar').onclick=()=>foco(true);
  $('#sairFoco').onclick=()=>foco(false);
  document.addEventListener('keydown',e=>{
    if(!chave || document.querySelector('dialog[open]'))return;
    const emFoco=document.body.classList.contains('foco');
    if(e.key==='F8'||(e.key==='Escape' && emFoco && !cm.state.completionActive && $('#buscaPdf').hidden)){
      e.preventDefault();foco(!emFoco);
    }
  });
  op.addEventListener('beforetoggle',e=>{
    if(e.newState!=='open')return;
    const {proj,compilando}=contexto();
    const lista=$('#principal');
    lista.replaceChildren(new Option('Detectar automaticamente',''),
      ...proj.arquivos.filter(a=>/\.tex$/i.test(a)).map(a=>new Option(a,a)));
    lista.value=proj.principal||'';
    lista.disabled=$('#capitulo').disabled=$('#zipProjeto').disabled=compilando;
    const r=$('#ferramentas').getBoundingClientRect();
    op.style.right=Math.max(8,innerWidth-r.right)+'px';
  });
  $('#principal').onchange=tentar(async e=>{
    const valor=e.target.value;
    op.hidePopover();
    if(await salvar())await principal(valor);
  });
  $('#capitulo').onclick=tentar(async()=>{
    op.hidePopover();
    if(!await salvar())return;
    const opcoes=await api.opcoes_capitulo(contexto().ativo);
    if(!opcoes.length)return perguntar({titulo:'Compilar capítulo',texto:'Inclua um capítulo no documento principal com \\include{capitulo}. Arquivos carregados com \\input continuam no documento inteiro.',botoes:[]});
    const r=await perguntar({titulo:'Compilar capítulo',texto:'A prévia temporária mantém o preâmbulo. O PDF completo fica preservado.',
      campos:[{nome:'rel',rotulo:'Capítulo',opcoes}],botoes:[{acao:'ok',rotulo:'Compilar',classe:'primario'}]});
    if(r)await compilar(false,r.rel);
  });
  $('#inteiro').onclick=tentar(()=>compilar());
  $('#zipProjeto').onclick=tentar(async()=>{
    op.hidePopover();
    if(await salvar() && await api.exportar_zip())status('Projeto exportado em ZIP');
  });
  return {
    memorizar, tutorial,
    iniciar(p){
      pronto=false;clearTimeout(timer);historicos.clear();
      chave=p.nome?p.recentes[0]:null;
      sessao={posicoes:{},abas:[],...p.sessao};
      sessao.abas=sessao.abas.filter(a=>p.arquivos.includes(a));
      abas.hidden=true;
      return p.pendente || (p.arquivos.includes(sessao.ativo)?sessao.ativo:null);
    },
    pronto(){pronto=true;agendar()},
    sair(rel) {
      if(!rel || contexto().tipo!=='texto' || !chave)return;
      guardarCursor();
      historicos.delete(rel);
      const texto=cm.getValue();
      if(texto.length<1000000 && (cm.historySize().undo||cm.historySize().redo))historicos.set(rel,[texto,cm.getHistory()]);
      if(historicos.size>8)historicos.delete(historicos.keys().next().value);
    },
    entrar(rel,arquivos) {
      if(!chave)return;
      sessao.abas=sessao.abas.filter(n=>arquivos.includes(n));
      if(!sessao.abas.includes(rel))sessao.abas.push(rel);
      const pos=sessao.posicoes[rel], hist=historicos.get(rel);
      desenhar();
      cm.refresh();
      if(hist && hist[0]===cm.getValue())cm.setHistory(hist[1]);
      if(pos){cm.setCursor(pos.cursor);cm.scrollTo(0,pos.top)}
      agendar();
    },
    remover(rel,novo){
      sessao.abas=sessao.abas.flatMap(n=>n===rel?(novo?[novo]:[]):[n]);
      if(novo && sessao.posicoes[rel])sessao.posicoes[novo]=sessao.posicoes[rel];
      delete sessao.posicoes[rel];historicos.delete(rel);desenhar();agendar();
      return sessao.abas.at(-1);
    }
  };
}

