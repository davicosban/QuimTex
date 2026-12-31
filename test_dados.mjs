import assert from 'node:assert/strict';
import {lerDados,grafico,tabela,escapar} from './web/dados.js';
const linhas=lerDados('x;y\n0;0,12\n1;0,14');
assert.equal(linhas[1][1],'0,12');
assert.equal(lerDados('a,b\n"x,y",1')[1][0],'x,y');
assert.equal(lerDados('a\tb\n"teste ""A"""\t1')[1][0],'teste "A"');
assert.throws(()=>lerDados('a;b\n1'));
assert.throws(()=>grafico(linhas,1,1,'linha'));
assert.deepEqual(grafico(linhas,0,1,'linha').xy,[[52,28],[299,147]]);
assert.equal(grafico(linhas,0,1,'pontos').linhasG.length,12);
assert.equal(escapar('x_1 & 8%'),'x\\_1 \\& 8\\%');
assert.ok(tabela(linhas,'Título').includes('\\begin{tabular}'));
assert.throws(()=>grafico([['a','b'],['1',''],['2','3']],0,1,'linha'));
console.log('10 verificações de dados passaram');

