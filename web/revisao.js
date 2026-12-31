// Conferência lexical conservadora. Não executa macros e não impede a compilação.
export function conferir(texto) {
  const blocos=[], pares=[], avisos=[];
  const tokens=/%[^\n]*|\\verb\*?([^a-zA-Z\s]).*?\1|\\begin\{(verbatim\*?|lstlisting|minted|comment)\}[\s\S]*?\\end\{\2\}|\\(begin|end)\s*\{([\w*@-]+)\}|\\(?:left|right|middle)\s*(?:\\\w+|\\.|.)|\\[a-zA-Z@]+|\\.|[{}()]|\${1,2}/g;
  const opostos={'{':'}','(':')','\\(':'\\)','\\[':'\\]'};
  let linha=0, inicio=0, anterior=0;
  for(const m of texto.matchAll(tokens)){
    const t=m[0];
    for(let i=anterior;i<m.index;i++) if(texto[i]==='\n'){linha++;inicio=i+1}
    anterior=m.index;
    const item={t,linha,ch:m.index-inicio};
    if(m[3]){
      if(m[3]==='begin') blocos.push({...item,nome:m[4]});
      else if(blocos.at(-1)?.nome===m[4]) blocos.pop();
      else {
        const esperado=blocos.at(-1)?.nome;
        avisos.push({...item,dica:esperado?'Confira o fechamento. Esperava \\end{'+esperado+'}.':'Falta \\begin{'+m[4]+'}.'});
        if(esperado) blocos.pop();
      }
    } else if(t in opostos) pares.push({...item,fim:opostos[t]});
    else if(t[0]==='$'){
      if(pares.at(-1)?.t===t) pares.pop();
      else pares.push({...item,fim:t});
    } else if(['}',')','\\)','\\]'].includes(t)){
      const k=pares.findLastIndex(p=>p.fim===t);
      if(k!==-1) pares.splice(k,1);
      else avisos.push({...item,dica:'Confira a abertura deste '+t+'.'});
    }
  }
  for(const p of blocos) avisos.push({...p,dica:'Feche o ambiente com \\end{'+p.nome+'}.'});
  for(const p of pares) avisos.push({...p,dica:'Falta fechar com '+p.fim+'.'});
  return avisos.sort((a,b)=>a.linha-b.linha).slice(0,100);
}

export function revisao(cm, ativo, ir) {
  const botao=document.querySelector('#diagnostico'), painel=document.querySelector('#dicas');
  let timer, marcas=[];
  function mostrar(){
    const lista=/\.tex$/i.test(ativo()) ? conferir(cm.getValue()) : [];
    botao.hidden=!lista.length;
    botao.textContent='⚠ '+lista.length;
    botao.title=lista.length?'Linha '+(lista[0].linha+1)+' · '+lista[0].dica:'';
    painel.replaceChildren();
    cm.operation(()=>{
      for(const m of marcas) m.clear();
      marcas=lista.map(p=>{
        const b=document.createElement('button');
        b.textContent='Linha '+(p.linha+1)+' · '+p.dica;
        b.onclick=()=>{ painel.hidePopover();ir(p.linha+1);cm.setCursor(p.linha,p.ch) };
        painel.append(b);
        return cm.markText({line:p.linha,ch:p.ch},{line:p.linha,ch:p.ch+p.t.length},
                            {className:'revisar',title:p.dica});
      });
    });
    if(!lista.length) painel.hidePopover();
  }
  cm.on('change',()=>{clearTimeout(timer);timer=setTimeout(mostrar,350)});
  painel.addEventListener('beforetoggle',()=>{
    const pos=botao.getBoundingClientRect();
    painel.style.top=pos.bottom+5+'px';
    painel.style.left=Math.max(6,Math.min(innerWidth-340,pos.left))+'px';
  });
}

