"""Índice local dos documentos, BibTeX e conferência de conservação."""
import json
import re
from collections import Counter
from fractions import Fraction
from functools import cache, lru_cache
from pathlib import Path

from quimica.balanco import analisar, proporcoes
from quimica.nomes_pt import sem_acento
from quimica.propriedades import ELEMENTOS
from quimica.reacao import DIATOMICOS, SETA

IGNORAR = re.compile(r"\\%|\\\\|%[^\n]*|\\verb\*?([^\w\s]).*?\1|\\begin\{(verbatim\*?|lstlisting|minted|comment)\}[\s\S]*?\\end\{\2\}")
TITULOS = 'part chapter section subsection subsubsection paragraph subparagraph'.split()
TOKEN = re.compile(r'\\('+'|'.join(TITULOS)+r'|include|input|label|bibliography|addbibresource|(?:eq|page|auto)?ref|cite\w*)\*?\s*(?:\[[^\]]*\]\s*){0,2}\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}|\\input\s+([^\s%{}]+)|\\end\{document\}')
BIB = re.compile(r'(?mi)^[ \t]*@([a-z]+)\s*[\{(]\s*([^\s,{}()]+)\s*,')
CAMPO = re.compile(r'(?i)\b(author|title|year|doi|journal|publisher)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|"([^"]*)"|(\d+))')

def limpar(texto):
    return IGNORAR.sub(lambda m:re.sub(r'[^\n]',' ',m[0]),texto)

@lru_cache(24)
def marcas(texto):
    """Comandos que interessam ao índice, na ordem: (comando, argumento, linha)."""
    texto=limpar(texto)
    achadas,pos,linha=[],0,1
    for m in TOKEN.finditer(texto):
        if m[0]==r'\end{document}':break
        linha+=texto.count('\n',pos,m.start())
        pos=m.start()
        achadas.append((m[1] or 'input',(m[2] if m[2] is not None else m[3]).strip(),linha))
    return achadas

@lru_cache(24)
def bib(texto,arquivo):
    return list(_bib(texto,arquivo))

def _bib(texto,arquivo):
    itens=list(BIB.finditer(texto))
    pos=0
    linha=1
    for i,m in enumerate(itens):
        linha+=texto.count('\n',pos,m.start())
        pos=m.start()
        if m[1].lower() in ('string','comment','preamble'):
            continue
        corpo=texto[m.end():itens[i+1].start() if i+1<len(itens) else None]
        dados={c[1].lower():' '.join(next(x for x in c.groups()[1:] if x is not None).split()) for c in CAMPO.finditer(corpo)}
        yield dict(arquivo=arquivo,linha=linha,tipo=m[1],chave=m[2],**dados)

def indexar(raiz,principal,arquivos,ativo='',edicao=''):
    """Usa o texto ainda em edição e não modifica as marcas de leitura do editor."""
    base=principal.parent
    vistos=set()
    por_nome={str((raiz/n).resolve()).casefold():n for n in arquivos if n.lower().endswith(('.tex','.bib'))}
    dados=dict(secoes=[],refs=[],rotulos=[],citadas=[],bibliografias=[],avisos=[],principal=principal.relative_to(raiz).as_posix())
    limite=24*1024**2
    def ler(n):
        nonlocal limite
        p=(raiz/n).resolve()
        if not p.is_relative_to(raiz) or not p.is_file():
            return ''
        if n==ativo:
            return edicao
        try:
            limite-=p.stat().st_size
            if limite<0: raise ValueError()
            return p.read_text('utf-8-sig')
        except (OSError,ValueError):
            dados['avisos'].append('Não foi possível indexar '+n+' (UTF-8, até 24 MiB no conjunto).')
            return ''
    def visitar(n,prof=0):
        if n in vistos or prof>48:return
        vistos.add(n)
        for cmd,arg,linha in marcas(ler(n)):
            if cmd in TITULOS:
                titulo=re.sub(r'\\(?:emph|textbf|textit|textrm|textsf|texttt)\s*\{([^{}]*)\}',r'\1',arg)
                dados['secoes'].append(dict(arquivo=n,linha=linha,nivel=TITULOS.index(cmd),titulo=' '.join(titulo.split())))
            elif cmd in ('input','include'):
                if not arg or '\\' in arg or ':' in arg or arg.startswith('/'):continue
                alvo=arg if arg.lower().endswith('.tex') else arg+'.tex'
                nome=por_nome.get(str((base/alvo).resolve()).casefold())
                if nome:visitar(nome,prof+1)
                elif alvo!='quimica.tex':dados['avisos'].append('Inclusão ausente: '+arg)
            elif cmd=='label':dados['rotulos'].append(arg)
            elif cmd.startswith('cite'):dados['citadas'].extend(x.strip() for x in arg.split(','))
            elif cmd in ('bibliography','addbibresource'):dados['bibliografias'].extend(x.strip() for x in arg.split(','))
    visitar(dados['principal'])
    for n in arquivos:
        if n.lower().endswith('.bib'):dados['refs'].extend(bib(ler(n),n))
    return dados

@cache
def catalogo():
    modelos=json.loads((Path(__file__).parent/'web/modelos.json').read_text('utf8'))['modelos']
    return {sem_acento(n):m['formula'] for m in modelos for n in m['nomes'] if n!=m['formula']}

def especie(texto):
    m=re.fullmatch(r'(?:(\d{1,6})(?:\s+|(?=[A-Z])))?(.+)',texto.strip())
    if not m or (m[1] and int(m[1])==0):raise ValueError('Confira os coeficientes e as espécies.')
    nome=m[2].strip()
    if re.match(r'^\d+\s',nome):raise ValueError('Coeficiente inválido.')
    chave=sem_acento(re.sub(r'\((?:aq|s|l|g)\)$','',nome).strip())
    try:
        c,carga,_=analisar(nome)
    except ValueError:
        formula=DIATOMICOS.get(chave) or ELEMENTOS.get(chave) or catalogo().get(chave)
        if not formula:raise ValueError('Não reconheci “'+nome+'”. Use a fórmula ou um nome do catálogo.') from None
        c,carga,_=analisar(formula)
    c['carga']=carga
    return int(m[1] or '1'),nome,c

@lru_cache(160)
def conferir(texto):
    if len(texto)>1800 or texto.count('+')>50 or texto.count('>')>24:raise ValueError('Divida a reação em etapas menores.')
    partes=SETA.split(texto.strip())
    if len(partes)<5:raise ValueError('Separe reagentes e produtos com -> ou <=>.')
    lados=[]
    for lado in partes[::4]:
        termos=re.split(r'\s+\+(?=\s|$)',lado.strip())
        if len(termos)==1 and '+' in lado and not re.search(r'\s\+\s',lado):
            termos=re.split(r'\+(?!\+|$|\s*$|\((?:aq|s|g|l)\))',lado.strip())
        lados.append([especie(t) for t in termos])
    etapas=[]
    for i,(a,b) in enumerate(zip(lados,lados[1:])):
        def soma(lado):
            total=Counter()
            for n,_,c in lado:total.update({k:n*v for k,v in c.items()})
            return total
        x,y=soma(a),soma(b)
        chaves=sorted((set(x)|set(y))-{'carga'})+['carga']
        if len(chaves)==1:raise ValueError('Inclua uma espécie com átomos.')
        linhas=[[k,str(x[k]),str(y[k])] for k in chaves]
        ok=all(l==r for _,l,r in linhas)
        sugestao=''
        if not ok and len(lados)==2:
            matriz=[[Fraction(c[k]*(1 if j<len(a) else -1)) for j,(_,_,c) in enumerate(a+b)] for k in chaves]
            v=proporcoes(matriz)
            if v and min(v)>0:
                termos=[('' if n==1 else str(n)+' ')+t[1] for n,t in zip(v,a+b)]
                seta=partes[1]+''.join('['+(s or '')+']' for s in partes[2:4] if s is not None)
                sugestao=' + '.join(termos[:len(a)])+' '+seta+' '+' + '.join(termos[len(a):])
        etapas.append(dict(ok=ok,linhas=linhas,sugestao=sugestao))
    return etapas

