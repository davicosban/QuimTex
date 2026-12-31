import { $, el, normalizar } from './util.js';
import { painelDados, tabela, escapar } from './dados.js';
import { painel3d } from './modelo.js';

const b=(texto,onclick,classe='')=>el('button',{textContent:texto,onclick,className:classe});
const opc=(v,t=v)=>el('option',{value:v,textContent:t});
function erro(t=''){$('#qtMensagem').textContent=t}
const tentar=fn=>async(...args)=>{erro();try{await fn(...args)}catch(e){erro(e.message||String(e))}};
export async function bancada(ctx,reacoes){
  const {cm,api,contexto,abrir,ir,listar,salvar,status}=ctx;
  const {ativo,proj,seq}=contexto(), dlg=$('#bancada'), area=$('#qtArea');
  const pos=cm.getCursor('from'), linha=cm.getLine(pos.line);
  const trecho=cm.getSelection();
  const alvo=[...linha.matchAll(/\\(?:quimica|formula|massa|lewis|percentual|iupac|funcao|condensada)(?:\[[^\]]*\])?\{([^{}]+)\}/g)].find(m=>m.index<=pos.ch&&pos.ch<=m.index+m[0].length);
  const reacao=reacoes.find(r=>r.linha===pos.line) || reacoes.find(r=>r.erro||r.etapas.some(e=>!e.ok))||reacoes[0];
  const ehTex=/\.tex$/i.test(ativo);
  let estado;
  function inserir(s,manter=false){
    if(!ehTex)return erro('Abra um arquivo .tex para inserir código.');
    if(contexto().ativo!==ativo||contexto().seq!==seq)return erro('O documento mudou. Reabra Ferramentas.');
    dlg.close();
    // Um comando inserido dentro de outro invalidaria o argumento químico.
    if(alvo&&!trecho&&/^\\(?:formula|quimica)\{/.test(s)){
      cm.replaceRange(s,{line:pos.line,ch:alvo.index},{line:pos.line,ch:alvo.index+alvo[0].length});
    }else if(manter || (!trecho && reacoes.some(r=>r.linha===pos.line)&&/^\\(?:reacao|ce)\{/.test(s))){
      let fim=cm.getCursor('to').line;
      const antes=cm.getRange({line:Math.max(0,fim-8),ch:0},{line:fim});
      if(antes.lastIndexOf('\\[')>antes.lastIndexOf('\\]')){
        for(let i=fim+1;i<=Math.min(fim+8,cm.lastLine());i++)if(cm.getLine(i).includes('\\]')){fim=i;break}
      }
      cm.replaceRange('\n'+s,{line:fim,ch:cm.getLine(fim).length});
    }else cm.replaceSelection(s);
    cm.focus();
  }
  const paineis={};
  function modo(id){
    erro();
    for(const botao of $('#modos').children)botao.setAttribute('aria-pressed',botao.dataset.modo===id);
    for(const [k,p] of Object.entries(paineis))p.hidden=k!==id;
    if(paineis[id])return;
    const p=paineis[id]=el('div',{className:'qtPainel',id:'qt-'+id});
    area.append(p);
    if(id==='dados')painelDados(p,inserir,trecho);
    if(id==='modelo')painel3d(p,inserir,alvo?.[1]||trecho.trim(),erro);
    if(id==='reacao')conferencia(p);
    if(id==='bib')referencias(p);
  }
  function conferencia(p){
    p.innerHTML='<label>Equação ou reação por nome<textarea id="qtEq" spellcheck="false" rows="2" placeholder="H2 + O2 -> H2O"></textarea></label><div class="qtLinha" id="qtAcoes"></div><div id="qtResultado" aria-live="polite"></div><p>A conferência compara átomos e carga. Não prevê se a reação ocorre. Use espaços ao redor de + e cargas como Fe^3+.</p>';
    const eq=$('#qtEq'), a=$('#qtAcoes'), saida=$('#qtResultado');
    let origem=reacao,versao=0, timer;
    eq.value=trecho||origem?.texto||'H2 + O2 -> H2O';
    if(!trecho&&!origem)eq.insertAdjacentElement('afterend',el('small',{textContent:'Exemplo editável. Substitua pela sua equação.'}));
    const validar=tentar(async()=>{
      clearTimeout(timer);
      const id=++versao;
      const [r]=await api.conferir_reacao([eq.value]);
      if(id!==versao||!p.isConnected)return;
      saida.replaceChildren();
      if(r.erro){saida.append(el('p',{textContent:r.erro,className:'qtErro'}));return}
      for(const [i,e] of r.etapas.entries()){
        const titulo=(r.etapas.length>1?'Etapa '+(i+1)+' · ':'')+(e.ok?'Átomos e carga conservados':'Há diferenças entre os lados');
        const linhas=[['Grandeza','Reagentes','Produtos'],...e.linhas.map(([k,...v])=>[k==='carga'?'Carga':k,...v])];
        const t=el('table',{});
        linhas.forEach((l,j)=>t.append(el('tr',{className:j&&l[1]!==l[2]?'qtErro':''},...l.map(x=>el(j?'td':'th',{textContent:x})))));
        saida.append(el('h3',{textContent:titulo,className:e.ok?'':'qtErro'}),t);
        const botoes=el('div',{className:'qtLinha'});
        if(e.sugestao){
          saida.append(el('p',{textContent:e.sugestao}));
          botoes.append(b('Usar sugestão',()=>{eq.value=e.sugestao;validar()},'primario'));
        }
        botoes.append(b('Inserir tabela',()=>inserir('\n'+tabela(linhas,'Conservação de átomos e carga')+'\n',true)));
        saida.append(botoes);
      }
    });
    if(reacoes.length){
      const sel=el('select',{title:'Reações no arquivo'},...reacoes.map((r,i)=>opc(i,'L'+(r.linha+1)+' · '+r.texto.slice(0,48))));
      sel.value=String(reacoes.indexOf(origem));
      sel.onchange=()=>{origem=reacoes[+sel.value];eq.value=origem.texto;validar()};
      a.append(sel,b('Ir à linha',()=>{dlg.close();ir(origem.linha+1)}),b('Atualizar equação',()=>{
        const de=cm.posFromIndex(origem.inicio),ate=cm.posFromIndex(origem.inicio+origem.texto.length);
        if(!eq.value.trim()||cm.getRange(de,ate)!==origem.texto)return erro('Confira a equação e reabra Ferramentas.');
        dlg.close();cm.replaceRange(eq.value.trim(),de,ate);cm.focus();
      }));
    }
    a.append(b('Conferir',validar),b('Inserir \\ce',()=>inserir('\\ce{'+eq.value.trim()+'}')),b('Inserir \\reacao',()=>inserir('\\reacao{'+eq.value.trim()+'}')));
    eq.oninput=()=>{versao++;clearTimeout(timer);saida.replaceChildren();timer=setTimeout(validar,360)};
    validar();
  }
  const referencias=tentar(async p=>{
    p.textContent='Lendo os arquivos BibTeX…';
    estado=await api.indice_cientifico(ativo,cm.getValue());
    if(!p.isConnected)return;
    p.innerHTML='<div class="qtLinha"><input type="search" id="qtBuscaBib" placeholder="Autor, título, ano, DOI ou chave" aria-label="Pesquisar referências"><button id="qtNova">Nova referência</button></div><p id="qtInfoBib"></p><div id="qtItens"></div><div id="qtArquivo" class="qtLinha"></div>';
    const base=estado.principal.split('/').slice(0,-1).join('/');
    const nomes=proj.arquivos.filter(a=>/\.bib$/i.test(a));
    if(!nomes.length)nomes.push((base?base+'/':'')+'referencias.bib');
    const arquivo=el('select',{title:'Arquivo BibTeX'},...nomes.map(n=>opc(n)));
    if(nomes.includes(ativo))arquivo.value=ativo;
    const cont=new Map();
    for(const r of estado.refs)cont.set(r.chave,(cont.get(r.chave)||0)+1);
    const faltam=[...new Set(estado.citadas.filter(x=>x&&!cont.has(x)))];
    const duplicadas=[...cont.keys()].filter(k=>cont.get(k)>1);
    const info=$('#qtInfoBib');
    info.textContent=estado.refs.length+' referências'+(faltam.length?' · Citações sem registro: '+faltam.join(', '):'')+(duplicadas.length?' · Chaves repetidas: '+duplicadas.join(', '):'')+(estado.bibliografias.length?' · Bibliografia: '+estado.bibliografias.join(', '):' · Nenhuma bibliografia vinculada.')+' '+estado.avisos.join(' ');
    const itens=$('#qtItens'),busca=$('#qtBuscaBib');
    function filtrar(){
      const q=normalizar(busca.value.trim());
      const encontrados=estado.refs.filter(r=>normalizar(Object.values(r).join(' ')).includes(q));
      itens.replaceChildren(...encontrados.slice(0,150).map(r=>{
        const titulo=el('strong',{textContent:r.title||r.chave});
        const sub=el('small',{textContent:[r.chave,r.author,r.year,r.doi,r.arquivo].filter(Boolean).join(' · ')});
        const citar=b('Citar',()=>inserir('\\cite{'+r.chave+'}'),'primario');
        citar.disabled=!ehTex||cont.get(r.chave)>1||/[\\%{}]/.test(r.chave);
        return el('div',{className:'qtLinha'},el('div',{},titulo,sub),b('Editar',tentar(async()=>{dlg.close();if(ativo===r.arquivo||await abrir(r.arquivo))ir(r.linha)})),citar);
      }));
      if(!encontrados.length)itens.textContent='Nenhuma entrada encontrada.';
      if(encontrados.length>150)itens.append('Mostrando 150 de '+encontrados.length+'. Refine a pesquisa.');
    }
    busca.oninput=filtrar;filtrar();
    $('#qtArquivo').append(arquivo,b('Inserir bibliografia',tentar(async()=>{
      if(!ehTex||ativo!==estado.principal)return erro('Abra o documento principal para inserir a bibliografia.');
      if(estado.bibliografias.length)return erro('O documento já tem uma bibliografia vinculada.');
      if(!proj.arquivos.includes(arquivo.value))return erro('Cadastre uma referência primeiro.');
      const prefixo=base?base+'/':'';
      if(!arquivo.value.startsWith(prefixo))return erro('Use um .bib na pasta do documento principal.');
      const nome=arquivo.value.slice(prefixo.length,-4);
      if(!/^[\p{L}\d_./-]+$/u.test(nome))return erro('Use um caminho sem espaços nem caracteres especiais.');
      const texto=cm.getValue(),fim=texto.lastIndexOf('\\end{document}');
      if(fim<0)return erro('Não encontrei o fim do documento.');
      dlg.close();
      cm.replaceRange('\n'+(texto.includes('\\bibliographystyle')?'':'\\bibliographystyle{plain}\n')+'\\bibliography{'+nome+'}\n',cm.posFromIndex(fim));
      cm.focus();
    })));
    $('#qtNova').onclick=()=>{
      const form=el('form',{className:'qtForm'});
      const campos={chave:'Chave',author:'Autor(es) separados por and',title:'Título',year:'Ano',journal:'Periódico / editora',doi:'DOI (opcional)'};
      const tipo=el('select',{},opc('article','Artigo'),opc('book','Livro'),opc('misc','Outro'));
      form.append(el('label',{},'Tipo',tipo));
      const values={};
      for(const [k,v] of Object.entries(campos)){
        values[k]=el('input',{required:!['doi','journal'].includes(k),maxLength:600});
        form.append(el('label',{},v,values[k]));
      }
      const voltar=b('Cancelar',()=>{form.remove();itens.hidden=false;$('#qtNova').disabled=false});
      voltar.type='button';
      form.append(el('div',{className:'qtLinha'},voltar,el('button',{className:'primario',textContent:'Salvar no .bib',type:'submit'})));
      itens.hidden=true;$('#qtNova').disabled=true;
      p.insertBefore(form,itens);values.chave.focus();
      form.onsubmit=tentar(async e=>{
        e.preventDefault();
        const chave=values.chave.value.trim();
        if(!/^[A-Za-z0-9_.:+-]+$/.test(chave)||cont.has(chave))return erro('Escolha uma chave única sem espaços ou acentos.');
        if(!/^\d{4}$/.test(values.year.value.trim())||!values.title.value.trim()||!values.author.value.trim())return erro('Informe autor, título e ano com quatro dígitos.');
        const campos=Object.entries(values).filter(([k,v])=>k!=='chave'&&v.value.trim()).map(([k,v])=>'  '+(k==='journal'&&tipo.value==='book'?'publisher':k)+' = {'+escapar(v.value.trim())+'}');
        const entrada='@'+tipo.value+'{'+chave+',\n'+campos.join(',\n')+'\n}\n';
        const nome=arquivo.value;
        form.querySelector('[type=submit]').disabled=true;
        try{
          if(!proj.arquivos.includes(nome))listar(await api.criar(nome));
          dlg.close();
          if(ativo!==nome&&!await abrir(nome))return;
          if(new RegExp('@\\w+\\s*[{(]\\s*'+chave.replace(/[.+]/g,'\\$&')+'\\s*,','i').test(cm.getValue()))return status('A chave já existe no arquivo.','erro');
          cm.replaceRange((cm.getValue()?'\n\n':'')+entrada,cm.posFromIndex(cm.getValue().length));
          if(!await salvar())return;
          if(ativo!==nome)await abrir(ativo);
          status('Referência '+chave+' salva em '+nome);
        }finally{form.querySelector('[type=submit]').disabled=false}
      });
    };
  });
  for(const botao of $('#modos').children)botao.onclick=()=>modo(botao.dataset.modo);
  $('#fimCiencia').onclick=()=>dlg.close();
  area.replaceChildren();
  dlg.onclose=()=>{area.replaceChildren();erro()};
  dlg.showModal();
  modo(!ehTex?'bib':alvo?'modelo':trecho.includes('\t')?'dados':/\\cite/.test(linha)?'bib':'reacao');
}

