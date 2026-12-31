import { svg } from './util.js';
// A tabela e o gráfico viram código editável e funcionam com LaTeX básico.
export function escapar(s){
  return String(s).replace(/[\\{}%&$#_^~]/g,c=>({'\\':'\\textbackslash{}','^':'\\textasciicircum{}','~':'\\textasciitilde{}'}[c]||'\\'+c));
}
export function lerDados(texto){
  const s=texto.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').trimEnd();
  if(s.length>150000)throw Error('Cole até 150 mil caracteres.');
  const cab=s.split('\n')[0], sep=cab.includes('\t')?'\t':cab.includes(';')?';':',';
  const linhas=[],l=[];
  let v='',aspas=false;
  for(let i=0;i<=s.length;i++){
    const c=s[i]??'\n';
    if(c==='"' && (aspas||!v)){
      if(aspas&&s[i+1]==='"'){v+='"';i++}else aspas=!aspas;
    }else if(!aspas&&(c===sep||c==='\n')){
      l.push(v.trim());v='';
      if(c==='\n'){if(l.some(x=>x))linhas.push(l.splice(0));else l.length=0}
    }else v+=c==='\n'?' ':c;
  }
  if(aspas)throw Error('Feche as aspas da célula.');
  if(linhas.length<2||linhas[0].length<2)throw Error('Inclua cabeçalhos e ao menos uma linha com duas colunas.');
  if(linhas.length>501||linhas[0].length>20)throw Error('Use até 500 pontos e 20 colunas.');
  const ruim=linhas.findIndex(l=>l.length!==linhas[0].length);
  if(ruim>=0)throw Error('Linha '+(ruim+1)+' com número diferente de colunas.');
  return linhas;
}
export function tabela(linhas,legenda){
  const linha=l=>l.map(escapar).join(' & ')+' \\\\';
  return ['\\begin{center}',...legenda?['\\textbf{'+escapar(legenda)+'}\\par\\smallskip']:[],
    '\\begin{tabular}{l'+'r'.repeat(linhas[0].length-1)+'}','\\hline',linha(linhas[0]),'\\hline',
    ...linhas.slice(1).map(linha),'\\hline','\\end{tabular}','\\end{center}'].join('\n');
}
const arred=x=>Number(x.toFixed(3));
export function grafico(linhas,x,y,modo,legenda){
  const num=(v,i)=>{
    const s=v.trim().replace(',','.');
    if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(s)||!Number.isFinite(+s)||Math.abs(+s)>1e100)throw Error('Confira os números da linha '+(i+2)+'.');
    return +s;
  };
  if(x===y)throw Error('Escolha colunas diferentes para X e Y.');
  const pts=linhas.slice(1).map((l,i)=>[num(l[x],i),num(l[y],i)]);
  if(pts.length<2)throw Error('Use ao menos dois pontos no gráfico.');
  const eixos=[0,1].map(k=>{
    const valores=pts.map(p=>p[k]);
    let a=Math.min(...valores),z=Math.max(...valores);
    if(a===z){const d=Math.abs(a)*.05||1;a-=d;z+=d}
    return {a,z};
  });
  const xy=pts.map(p=>p.map((v,k)=>arred((k?28:52)+(k?119:247)*(v-eixos[k].a)/(eixos[k].z-eixos[k].a))));
  const textos=[],linhasG=[[52,28,302,28],[52,28,52,150]];
  for(let i=0;i<=4;i++){
    const t=i/4;
    const [u,v]=[52+247*t,28+119*t];
    const tick=({a,z})=>String(Number((a+(z-a)*t).toPrecision(5))).replace('.',',');
    textos.push([u,18,tick(eixos[0]),''],[47,v,tick(eixos[1]),'r']);
    linhasG.push([u,28,u,25],[49,v,52,v]);
  }
  textos.push([175,5,linhas[0][x],''],[52,162,linhas[0][y],'l']);
  if(modo==='linha')xy.slice(1).forEach(([u,v],i)=>linhasG.push([...xy[i],u,v]));
  const tex=['\\begin{center}',...legenda?['\\textbf{'+escapar(legenda)+'}\\par\\smallskip']:[],
    '\\setlength{\\unitlength}{0.0031\\linewidth}','\\begin{picture}(320,174)','\\scriptsize',
    ...linhasG.map(([a,b,c,d])=>'\\qbezier('+a+','+b+')('+arred((a+c)/2)+','+arred((b+d)/2)+')('+c+','+d+')'),
    ...xy.map(([u,v])=>'\\put('+u+','+v+'){\\circle*{3}}'),
    ...textos.map(([u,v,s,al])=>'\\put('+u+','+v+'){\\makebox(0,0)'+(al?'['+al+']':'')+'{'+escapar(s)+'}}'),
    '\\end{picture}','\\end{center}'];
  return {codigo:tex.join('\n'),xy,linhasG,textos};
}
function visualizar(g){
  const s=svg('svg',{viewBox:'0 0 320 174',role:'img','aria-label':'Prévia dos pontos'});
  for(const [x1,y1,x2,y2] of g.linhasG)s.append(svg('line',{x1,y1:174-y1,x2,y2:174-y2,stroke:'currentColor','stroke-width':.7}));
  for(const [x,y] of g.xy)s.append(svg('circle',{cx:x,cy:174-y,r:2,fill:'var(--f4)'}));
  for(const [x,y,t,a] of g.textos)s.append(svg('text',{x,y:176-y,fill:'currentColor','font-size':7,'text-anchor':a==='l'?'start':a==='r'?'end':'middle'},t));
  return s;
}
export function painelDados(p,inserir,trecho){
  p.innerHTML='<div class="qtLinha"><select id="qtTipo" aria-label="Tipo de visualização"><option value="tabela">Tabela</option><option value="linha">Linhas e pontos</option><option value="pontos">Dispersão</option></select><input id="qtLegenda" placeholder="Título opcional" aria-label="Título"><button class="primario" id="qtGerar">Inserir no texto</button></div><div class="qtCol"><div><label>Dados com cabeçalhos<textarea rows="9" id="qtDados" spellcheck="false"></textarea></label><p>Cole uma planilha ou CSV. Para vírgulas decimais, separe as colunas com tabulação ou ponto e vírgula.</p><div class="qtLinha" id="qtEixos">X <select aria-label="Coluna X"></select> Y <select aria-label="Coluna Y"></select></div></div><div id="qtGrafico"></div></div><div id="qtNota"></div>';
  const $=s=>p.querySelector(s),tipo=$('#qtTipo'),dados=$('#qtDados'),legenda=$('#qtLegenda'),prev=$('#qtGrafico'),gerar=$('#qtGerar');
  const [x,y]=p.querySelectorAll('#qtEixos select');
  dados.value=trecho&&/[\t;,]/.test(trecho)?trecho:'Tempo (min)\tConcentração (mol/L)\n0\t0,80\n2\t0,62\n4\t0,48\n6\t0,37\n8\t0,29';
  const exemplo=dados.value;
  function render(){
    prev.replaceChildren();gerar.disabled=true;
    const tab=tipo.value==='tabela';
    $('#qtEixos').hidden=tab;
    try{
      const l=lerDados(dados.value);
      for(const sel of [x,y]){
        const i=sel.selectedIndex;
        sel.replaceChildren(...l[0].map((s,k)=>new Option(s||'Coluna '+(k+1),k)));
        sel.selectedIndex=i>=0&&i<l[0].length?i:Number(sel===y);
      }
      let codigo;
      if(tab){
        const t=document.createElement('table');
        l.slice(0,51).forEach(row=>{const tr=t.insertRow();row.forEach(s=>tr.insertCell().textContent=s)});
        prev.append(t);codigo=tabela(l,legenda.value);
      }else{
        const g=grafico(l,+x.value,+y.value,tipo.value,legenda.value);
        prev.append(visualizar(g));codigo=g.codigo;
      }
      $('#qtNota').textContent=(dados.value===exemplo&&!trecho?'Exemplo simulado · ':'')+(l.length-1)+' linhas · '+l[0].length+' colunas'+(tab&&l.length>51?' · Prévia limitada a 50 linhas. Divida tabelas longas antes de imprimir.':'');
      gerar.disabled=false;gerar.onclick=()=>inserir('\n'+codigo+'\n');
    }catch(e){$('#qtNota').textContent=e.message}
  }
  p.oninput=render;render();
}

