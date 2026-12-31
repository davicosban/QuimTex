// As coordenadas são conformações calculadas. A rotação transforma o espaço 3D antes da projeção.
import { normalizar } from './util.js';
const cores={C:'#47566c',O:'#e24c51',N:'#4684ef',H:'#f1f4fb',S:'#edba30',Br:'#ad4c33',Cl:'#39b665',I:'#a276de',F:'#63d5ac',P:'#f78c31'};
let modelos;
export async function painel3d(p,inserir,entrada,erro){
  p.innerHTML='<div class="qtLinha"><input id="qtNome" type="search" placeholder="Nome ou fórmula" aria-label="Buscar molécula"><select id="qtMolecula" aria-label="Molécula"></select><button id="qtReset">Redefinir</button></div><div class="qtCol qtVista"><canvas id="qtCanvas" tabindex="0" aria-label="Modelo tridimensional. Use as setas para girar e mais ou menos para ampliar."></canvas><div><h3 id="qtFormula"></h3><p id="qtMassa"></p><div id="qtLegenda3d"></div><div class="qtLinha"><button id="qtH" aria-pressed="true">Hidrogênios</button><button id="qtRot" aria-pressed="false">Girar</button></div><div class="qtLinha"><button id="qtDesenho" class="primario">Inserir estrutura</button><button id="qtTexto">Inserir fórmula</button></div><p id="qtMetodo"></p></div></div><p>Arraste para girar e use a roda para ampliar. A estrutura no PDF é bidimensional. Uma conformação calculada não determina todas as geometrias possíveis.</p>';
  const $=s=>p.querySelector(s),canvas=$('#qtCanvas'),lista=$('#qtMolecula'),busca=$('#qtNome');
  try{
    modelos??=await (await fetch('./modelos.json')).json();
  }catch{return erro('Não foi possível abrir o catálogo 3D.')}
  if(!p.isConnected)return;
  const ctx=canvas.getContext('2d');
  const nomes=modelos.modelos.flatMap(m=>m.nomes.map(nome=>({nome,m}))).sort((a,b)=>a.nome.localeCompare(b.nome,'pt'));
  let modelo,nome,rx,ry,zoom,h=true,girar=false,quadro=0,anterior;
  canvas.width=940;canvas.height=608;
  function desenhar(){
    if(!modelo)return;
    const w=canvas.width,alt=canvas.height;
    ctx.clearRect(0,0,w,alt);
    const raio=Math.max(1.2,...modelo.atomos.map(([,x,y,z])=>Math.hypot(x,y,z)));
    const esc=alt*.39/(raio+.32)*zoom;
    const pontos=modelo.atomos.map(([s,x,y,z])=>{
      const a=x*Math.cos(ry)+z*Math.sin(ry),d=z*Math.cos(ry)-x*Math.sin(ry);
      const b=y*Math.cos(rx)-d*Math.sin(rx),c=d*Math.cos(rx)+y*Math.sin(rx);
      const k=esc/(1-c/(raio*5));
      return {s,x:w/2+a*k,y:alt/2-b*k,z:c,r:(s==='H'?.216:.34)*k,cor:cores[s]||'#74afb9'};
    });
    const objetos=[];
    const visivel=a=>h||a.s!=='H';
    for(const [i,j,n] of modelo.ligacoes){
      const a=pontos[i],b=pontos[j];
      if(!visivel(a)||!visivel(b))continue;
      const dx=b.x-a.x,dy=b.y-a.y,len=Math.max(1,Math.hypot(dx,dy));
      for(let k=0;k<n;k++){
        const off=(k-(n-1)/2)*esc*.17;
        for(let q=0;q<12;q++){
          const x=a.x-off*dy/len,y=a.y+off*dx/len;
          objetos.push({z:a.z+(b.z-a.z)*(q+.5)/12,pintar:()=>{
            ctx.strokeStyle=q<6?'#8996ab':'#a6b1c1';ctx.lineWidth=esc*(n>1?.09:.13);
            ctx.lineCap='round';ctx.beginPath();ctx.moveTo(x+dx*q/12,y+dy*q/12);
            ctx.lineTo(x+dx*(q+1)/12,y+dy*(q+1)/12);ctx.stroke();
          }});
        }
      }
    }
    for(const a of pontos.filter(visivel)){
      objetos.push({z:a.z+a.r/esc*.85,pintar:()=>{
        const {x,y,r,cor}=a;
        const g=ctx.createRadialGradient(x-.33*r,y-.4*r,0,x,y,r);
        g.addColorStop(0,'#fff');g.addColorStop(.38,cor);g.addColorStop(.97,cor);g.addColorStop(1,'#212939');
        ctx.fillStyle=g;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();
        const sombra=ctx.createLinearGradient(x,y-r,x+r*.4,y+r);
        sombra.addColorStop(.18,'#0000');sombra.addColorStop(1,'#11193188');
        ctx.fillStyle=sombra;ctx.fill();
      }});
    }
    objetos.sort((a,b)=>a.z-b.z).forEach(o=>o.pintar());
  }
  function animar(t){
    quadro=0;
    if(!p.isConnected||p.hidden){girar=false;$('#qtRot').setAttribute('aria-pressed','false');return}
    if(girar){
      ry+=Math.min(60,t-(anterior||t))*.0008;anterior=t;
      quadro=requestAnimationFrame(animar);
    }
    desenhar();
  }
  const atualizar=()=>{if(!quadro)quadro=requestAnimationFrame(animar)};
  const reset=()=>{rx=-.39;ry=.43;zoom=1;desenhar()};
  function selecionar(){
    const item=nomes[+lista.value];
    nome=item.nome;modelo=item.m;
    $('#qtFormula').textContent=modelo.formula;
    $('#qtMassa').textContent='Massa exata calculada de '+modelo.massa.toLocaleString('pt-BR',{maximumFractionDigits:5})+' Da';
    $('#qtMetodo').textContent='RDKit '+modelos.rdkit+' · '+modelo.metodo;
    $('#qtLegenda3d').replaceChildren(...[...new Set(modelo.atomos.map(a=>a[0]))].map(s=>{
      const e=document.createElement('span');e.textContent=s+' × '+modelo.atomos.filter(a=>a[0]===s).length;e.style.borderColor=cores[s]||'#74afb9';return e;
    }));
    const alt=modelo.nomes.find(n=>n!==modelo.formula&&!/^[A-Z0-9]+$/.test(n));
    const alvo=nome===modelo.formula?alt:nome;
    $('#qtDesenho').disabled=!alvo;
    $('#qtDesenho').onclick=()=>inserir('\\quimica{'+alvo+'}');
    $('#qtTexto').onclick=()=>inserir('\\formula{'+modelo.formula+'}');
    $('#qtH').disabled=modelo.atomos.every(a=>a[0]==='H');
    if($('#qtH').disabled)h=true;
    $('#qtH').setAttribute('aria-pressed',h);
    reset();
  }
  function filtrar(){
    const q=normalizar(busca.value.trim());
    lista.replaceChildren(...nomes.flatMap(({nome,m},i)=>normalizar(nome+' '+m.formula).includes(q)?[new Option(nome+' · '+m.formula,i)]:[]));
    const achado=nomes.findIndex(a=>normalizar(a.nome)===q);
    if(achado>=0)lista.value=String(achado);
    const vazio=!lista.options.length;
    $('.qtVista').hidden=vazio;
    erro(vazio?'Sem modelo no catálogo local. Pesquise outro composto.':'');
    if(!vazio)selecionar();
  }
  busca.oninput=filtrar;lista.onchange=selecionar;
  $('#qtRot').onclick=e=>{girar=!girar;anterior=null;e.target.setAttribute('aria-pressed',girar);atualizar()};
  $('#qtH').onclick=e=>{h=!h;e.target.setAttribute('aria-pressed',h);desenhar()};
  $('#qtReset').onclick=reset;
  canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId);
  canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId)){rx+=e.movementY*.012;ry+=e.movementX*.012;desenhar()}};
  const ampliar=f=>{zoom=Math.max(.38,Math.min(4,zoom*f));desenhar()};
  canvas.onwheel=e=>{e.preventDefault();ampliar(Math.exp(-e.deltaY*.001))};
  canvas.onkeydown=e=>{
    const d={ArrowUp:[-.14,0],ArrowDown:[.14,0],ArrowLeft:[0,-.14],ArrowRight:[0,.14]}[e.key];
    if(d){e.preventDefault();rx+=d[0];ry+=d[1];desenhar()}
    else if(['+','=','-'].includes(e.key))ampliar(e.key==='-'?.87:1.15);
  };
  if(entrada){busca.value=entrada;filtrar()}
  else{filtrar();lista.value=String(nomes.findIndex(a=>a.nome==='benzeno'));selecionar()}
}

