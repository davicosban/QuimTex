"""Regressões offline de sessões, exportação e química."""
import importlib.machinery
import importlib.util
import os
import tempfile
import time
import zipfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from quimica.balanco import analisar, balancear
from quimica.estrutural import lewis
from quimica.propriedades import percentual


class TestRecursos(TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(pasta.cleanup)
        self.base = Path(pasta.name).resolve()
        self.p = self.base / 'química'
        self.p.mkdir()
        self.tex = self.p/'main.tex'
        self.tex.write_text(r'\documentclass{article}\begin{document}oi\end{document}', 'utf8')
        loader = importlib.machinery.SourceFileLoader('ed_teste',str(Path(__file__).with_name('editor.pyw')))
        self.ed = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name,loader))
        with patch.dict(os.environ, QUIMTEX_ESTADO=str(self.base/'teste.json')):
            loader.exec_module(self.ed)
        self.api = self.ed.Api(self.p)
        self.addCleanup(self.api._previa.limpar)
        self.addCleanup(self.api._espera.encerrar)

    def test_passada_adiantada(self):
        doc = '\\documentclass{article}\n\\begin{document}\nVeja \\ref{b}.\n\\section{B}\\label{b}\n\\end{document}'
        usadas, usar = [], self.api._espera.usar

        def espiar(*a):
            r = usar(*a)
            usadas.append(r is not None)
            return r
        self.api._espera.usar = espiar

        def preparar():                 # a compilação anterior também prepara, em outra linha de execução
            fim = time.monotonic()+30
            while not self.api._espera.pronta() and time.monotonic() < fim:
                self.api._espera.preparar(self.tex,self.p)
                time.sleep(.02)

        def compilar(texto, preparado=True, **kw):
            self.tex.write_text(texto,'utf8')
            if preparado:
                preparar()
            usadas.clear()
            return self.api.compilar('main.tex',**kw)
        compilar(doc,preparado=False)
        r = compilar(doc.replace('Veja','Leia'))
        self.assertEqual((usadas,r['erros'],r['motor']),([True],[],'pdfLaTeX'))
        r = compilar(doc.replace('Veja','Veja \\nada'))
        self.assertEqual((usadas,r['erros'][0]['linha'],r['erros'][0]['arquivo']),([True],3,'main.tex'))
        compilar(doc)
        novo = doc.replace('Veja','\\section{A}Veja')
        self.assertEqual(compilar(novo,rapido=True)['motor'],'parcial')
        self.assertEqual(self.api.compilar('main.tex')['motor'],'pdfLaTeX')
        self.assertIn('{{2}{1}',self.tex.with_suffix('.aux').read_text('utf8'))
        preparar()
        self.tex.write_text(novo.replace('{article}','{report}'),'utf8')          # o preâmbulo lido não vale mais
        usadas.clear()
        self.api.compilar('main.tex')
        self.assertEqual(usadas[0],False)
        self.assertIn('report.cls',self.tex.with_suffix('.log').read_text('utf8'))

    def test_puxa_caption(self):
        self.tex.write_text('\\documentclass{article}\n\\usepackage[T1]{fontenc}\n\\begin{document}\n\\captionof{table}{Uma}\n'
                            '\\begin{figure}\\begin{subfigure}{3cm}a\\caption{b}\\end{subfigure}\\end{figure}\n\\end{document}\n','utf8')
        r = self.api.compilar('main.tex')
        self.assertEqual(set(r['faltam']),{r'\usepackage{caption}',r'\usepackage{subcaption}'})
        self.api.adicionar_pacotes('main.tex',r['faltam'])
        r = self.api.compilar('main.tex')
        self.assertEqual(([e for e in r['erros'] if e['tipo']=='erro'],'pdf' in r),([],True))

    def test_puxa_os_pacotes_novos(self):
        self.tex.write_text('\\documentclass{article}\n\\usepackage[T1]{fontenc}\n\\usepackage{lmodern,graphicx,microtype,cleveref}\n\\begin{document}\n'
                            '\\onehalfspacing\\enquote{a}\\fancyhf{}\\titlespacing{\\section}{0pt}{1em}{1em}\n\\begin{tabular}{c}\\cellcolor{red}a\\end{tabular}\n'
                            '\\begin{wrapfigure}{r}{2cm}b\\end{wrapfigure}Texto.\\floatstyle{plain}\\includepdf{x.pdf}\n\\end{document}\n','utf8')
        r = self.api.compilar('main.tex')
        self.assertEqual(set(r['faltam']),{rf'\usepackage{{{p}}}' for p in 'setspace csquotes fancyhdr titlesec colortbl wrapfig float pdfpages'.split()})

    def test_hifenizacao_em_portugues(self):
        self.tex.write_text('\\documentclass{article}\n\\usepackage[brazilian]{babel}\n\\begin{document}\n\\showhyphens{hidrocarbonetos carbono}x\n\\end{document}\n','utf8')
        self.api.compilar('main.tex')
        self.assertIn('hi-dro-car-bo-ne-tos car-bono',self.tex.with_suffix('.log').read_text('utf8','replace'))

    def test_desenho_vira_imagem(self):
        import base64, re, struct, zlib
        texto = ('\\documentclass[12pt]{article}\n\\usepackage[margin=2cm]{geometry}\n\\usepackage{xcolor,chemfig}\n\\usepackage[version=4]{mhchem}\n\\input{quimica}\n'
                 '\\usepackage{hyperref}\n\\begin{document}\n\\newcommand{\\alvo}{{\\color{red}\\bullet}}\nTexto.\n\\end{document}\n')
        self.tex.write_text(texto,'utf8')
        def medida(trecho):
            pdf = base64.b64decode(self.api.desenho('main.tex',trecho))
            pdf += b''.join(zlib.decompressobj().decompress(s) for s in re.findall(rb'stream\r?\n(x.+?)endstream',pdf,re.S))
            self.assertEqual(len(re.findall(rb'/Type\s*/Page\b',pdf)),1,trecho)
            return [float(n) for n in re.search(rb'/MediaBox\s*\[0 0 ([\d.]+) ([\d.]+)\]',pdf).groups()]
        for trecho in (r'\quimica{R-C*(-R)-R}',r'\lewis{H2O}',r'\chemfig{R-#(,0pt)[:30]\alvo}',r'\mecanismo{HO^-@1 + H3C!1-@2Br!2}',
                       r'\quimica{benzeno(1-R)}[Anel]',r'\newman{CH3 H H / CH3 H H}',r'\fischer{CHO, H-OH, CH2OH}',r'\cadeira{1-OH eq}'):
            l, a = medida(trecho)
            self.assertTrue(20 < l < 250 and 8 < a < 200,(trecho,l,a))
        self.assertEqual((self.tex.read_text('utf8'),[p.name for p in self.p.iterdir()]),(texto,['main.tex']))
        for errado, aviso in ((r'\quimica{etanoll}','reconhecido'),(r'\chemfig{\nada}',r'\nada')):
            with self.assertRaisesRegex(ValueError,re.escape(aviso)):
                self.api.desenho('main.tex',errado)
        png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
        with patch.object(self.api,'_escolher',return_value=str(self.p/'x.png')) as escolher:
            self.assertTrue(self.api.salvar_imagem(base64.b64encode(png).decode(),600,'{R-C(=O)-OH}'))
        self.assertEqual(escolher.call_args.kwargs['save_filename'],'R-C-O-OH.png')
        novo = (self.p/'x.png').read_bytes()
        self.assertEqual((novo[37:41],struct.unpack('>IIB',novo[41:50])),(b'pHYs',(23622,23622,1)))
        self.assertEqual(struct.unpack('>I',novo[50:54])[0],zlib.crc32(novo[37:50]))
        self.assertEqual(novo[:33]+novo[54:],png)

    def test_mecanismo_que_so_desceu(self):
        from compilador import sem_deslocamento as relativo
        aux = lambda *p: b"\\relax \n\\relax %%mecanismo\n\\pgfsyspdfmark {pgfid1}{%d}{%d}\n\\pgfsyspdfmark {pgfid2}{%d}{%d}\n" % p
        self.assertEqual(relativo(aux(10,900,50,905)),relativo(aux(10,700,50,705)))
        self.assertNotEqual(relativo(aux(10,900,50,905)),relativo(aux(10,700,50,600)))
        solta = aux(1,2,3,4).replace(b"%mecanismo",b"")                            # \chemmove escrito à mão: sempre refaz
        self.assertEqual(relativo(solta),solta)

    def test_tex_novo(self):
        self.api.criar('cap.tex')
        self.assertEqual((self.p/'cap.tex').read_text('utf8'),'')
        self.tex.unlink()
        self.api.criar('doc.tex')
        doc = (self.p/'doc.tex').read_text('utf8')
        for parte in (r'\title{',r'\author{',r'\date{',r'\maketitle'):
            self.assertIn(parte,doc)

    def test_capitulo_primeiro(self):
        (self.p/'cap.tex').write_text('texto','utf8')
        self.tex.write_text('\\documentclass{article}\n\\begin{document}\n\\include{cap}\n\\end{document}','utf8')
        r = self.api.compilar('main.tex','cap.tex')
        self.assertEqual(r['erros'],[])
        self.assertIn('pdf',r)

    def test_recuperacao(self):
        self.api.ler('main.tex')
        self.api.rascunho('main.tex','edição não salva',1)
        self.tex.write_text('mudou por fora','utf8')
        outra = self.ed.Api(self.p)
        self.assertEqual(outra.ler('main.tex')['recuperar'],'edição não salva')
        outra.tratar_rascunho('main.tex',False)
        self.assertEqual(outra.versao('main.tex',outra.historico('main.tex')[0]),'edição não salva')
        self.assertEqual(self.tex.read_text('utf8'),'mudou por fora')
        self.assertNotIn('recuperar',outra.ler('main.tex'))

    def test_exporta_exibido(self):
        f=self.tex.with_suffix('.pdf')
        f.write_bytes(b'%PDF exibido')
        url=self.api.pdf_atual()
        self.api.confirmar_pdf(url)
        for i in range(6):
            f.write_bytes(b'%PDF inesperado'+b'a'*i)
            self.api.pdf_atual()
        destino=self.base/'copia.pdf'
        self.api._escolher=lambda *a,**kw:str(destino)
        self.assertTrue(self.api.salvar_pdf(url))
        self.assertEqual(destino.read_bytes(),b'%PDF exibido')
        with self.assertRaises(ValueError):
            self.api.salvar_pdf('/previa/../main.tex')

    def test_projeto(self):
        (self.p/'.historico').mkdir()
        (self.p/'.historico'/'privado.txt').write_text('teste')
        (self.p/'imagem.png').write_bytes(b'imagem')
        (self.p/'main.aux').touch()
        (self.p/'quimica.tex').write_text('pacote')
        destino=self.base/'fontes.zip'
        self.api._escolher=lambda *a,**kw:str(destino)
        self.api.exportar_zip()
        with zipfile.ZipFile(destino) as z:
            self.assertEqual(set(z.namelist()),{'main.tex','imagem.png','quimica.tex'})
        self.api.inicio()
        self.api.organizar(str(self.p),'fixar')
        self.api.organizar(str(self.p),'duplicar','Cópia')
        self.assertTrue((self.base/'Cópia/main.tex').is_file())
        self.assertFalse((self.base/'Cópia/.historico').exists())
        r=self.api.organizar(str(self.p),'renomear','Aula')
        self.assertIn(str(self.base/'Aula'),r['fixos'])
        self.assertTrue((self.base/'Aula/.historico/privado.txt').exists())

    def test_principal_e_sessao(self):
        p=self.p/'outro.tex'
        p.write_bytes(self.tex.read_bytes())
        self.api.definir_principal(p.name)
        self.api.sessao(str(self.p),{'ativo':'outro.tex','pdf':{'n':9}})
        self.api.preferencias({'tam':18})
        outra=self.ed.Api(self.p)
        self.assertEqual(outra._achar_principal('main.tex'),p)
        self.assertEqual(outra.projeto()['sessao']['pdf']['n'],9)
        self.assertEqual(outra.preferencias()['tam'],18)
        self.assertEqual(outra.elementos()['Fe'][1],26)
        self.assertEqual(len(outra.elementos()),118)

    def test_ions_e_hidratos(self):
        self.assertEqual(analisar("CuSO4·5H2O")[0],{'Cu':1,'S':1,'O':9,'H':10})
        self.assertEqual(balancear("Ag+(aq) + Cl-(aq) -> AgCl(s)"), "Ag^+(aq) + Cl^-(aq) -> AgCl(s)")
        self.assertEqual(balancear("Fe^3+ + e^- -> Fe^2+"), "Fe^3+ + e^- -> Fe^2+")
        self.assertEqual(balancear("Ca^2+ + Cl- -> CaCl2"),"Ca^2+ + 2 Cl^- -> CaCl2")
        with self.assertRaises(ValueError):
            balancear("Fe^3+ -> Fe^2+")
        self.assertIn('88,81',percentual('H2O'))
        self.assertEqual(lewis('O').count('circle'),4)
        self.assertEqual(lewis('N').count('circle'),2)

