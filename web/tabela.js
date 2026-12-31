// A identidade do QuimTex: cada projeto é uma célula de elemento, e a tela inicial mostra a tabela periódica.
const GRUPOS = `H . . . . . . . . . . . . . . . . He
Li Be . . . . . . . . . . B C N O F Ne
Na Mg . . . . . . . . . . Al Si P S Cl Ar
K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr
Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe
Cs Ba . Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn
Fr Ra . Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og
. . . La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu
. . . Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr`;
const PRIMEIROS = [1, 3, 11, 19, 37, 55, 87, 57, 89];      // número atômico que abre cada linha
const cor = grupo => grupo < 3 ? 1 : grupo < 13 ? 2 : grupo < 15 ? 3 : grupo < 17 ? 4 : grupo - 12;    // --f1 a --f6

export function celula(simbolo, familia, numero = '') {
  const c = document.createElement('span'), n = document.createElement('small');
  c.className = 'celula f' + familia;
  c.setAttribute('aria-hidden', 'true');
  n.textContent = numero;
  c.append(n, simbolo);
  return c;
}

export function montarTabela(destino, primeiroGrupo = 12) {
  GRUPOS.split('\n').forEach((linha, l) => {
    let z = PRIMEIROS[l];
    linha.split(' ').forEach((s, i) => {
      const grupo = i + 1;
      if (s === '.') { if ((l === 5 || l === 6) && grupo === 3) z += 15; return; }    // os lantanídeos e actinídeos ficam embaixo
      const n = z++;
      if (grupo < primeiroGrupo) return;
      const c = celula(s, l > 6 ? 2 : cor(grupo), n);
      c.dataset.elemento = s;
      c.removeAttribute('aria-hidden');
      c.setAttribute('role','button');
      c.setAttribute('aria-label',s+' · '+n);
      c.tabIndex=0;
      c.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();c.click()}};
      c.style.gridArea = `${l > 6 ? l + 2 : l + 1} / ${grupo - primeiroGrupo + 1}`;
      destino.append(c);
    });
  });
}

// "Química orgânica" vira Qo, "Lista 3 de estequiometria" vira Le. A cor sai do caminho e não muda entre sessões.
export function elemento(nome, caminho) {
  const palavras = nome.split(/[^\p{L}\p{N}]+/u).filter(p => p && !/^(d[aeo]s?|e|em|n[ao]s?|para|com)$/i.test(p));
  const letras = palavras.length > 1 ? palavras[0][0] + palavras.at(-1)[0] : (palavras[0] ?? '?').slice(0, 2);
  let h = 2166136261;                                        // FNV-1a
  for (const x of caminho.toLowerCase()) h = Math.imul(h ^ x.codePointAt(0), 16777619);
  h = (h ^ h >>> 15) >>> 0;
  return [letras[0].toUpperCase() + letras.slice(1).toLowerCase(), h % 6 + 1];
}
