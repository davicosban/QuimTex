"""Teste do motor, sem janela: py teste.py"""
import importlib.machinery, os, pathlib, tempfile, zipfile

tmp = pathlib.Path(tempfile.mkdtemp())
os.environ["FOLHA_ESTADO"] = str(tmp / "estado.json")
ed = importlib.machinery.SourceFileLoader("ed", str(pathlib.Path(__file__).with_name("editor.pyw"))).load_module()

proj = tmp / "projeto ção"
proj.mkdir()
texto = ed.MODELOS["Química orgânica"].replace(r"\quimica{etanol}", "\\tableofcontents\n\\input{cap}\n")
(proj / "main.tex").write_bytes(texto.replace("\n", "\r\n").encode())
(proj / "cap.tex").write_text("\\section{Ácidos}\n\\quimica{ácido etanoico}\n", encoding="utf-8")
api = ed.Api(str(proj))

# salvar preserva CRLF e acentos, guarda versão e detecta mudança por fora
lido = api.ler("main.tex")["texto"]
api.rascunho("main.tex", lido + "% é\n", 1)
assert api.gravar_pendente() == {"ok": True}
assert b"% \xc3\xa9\r\n" in (proj / "main.tex").read_bytes()
assert api.versao("main.tex", api.historico("main.tex")[0]) == lido
os.utime(proj / "main.tex", (1, 1))
api.rascunho("main.tex", "x", 2)
assert api.gravar_pendente() == {"conflito": "main.tex"}
api.descartar()
api.ler("main.tex")

# compila com sumário e \quimica num \input
r = api.compilar("cap.tex")
assert "pdf" in r and not [e for e in r["erros"] if e["tipo"] == "erro"], r["erros"]
assert "chemfig" in (proj / "quimica.tex").read_text("utf-8")
assert not (proj / ".folha-quimica.tex").exists()

# SyncTeX ida e volta
onde = api.ir_para_pdf("cap.tex", 2)
assert onde, "synctex view"
volta = api.ir_para_codigo(onde["pagina"], onde["x"] + 2, onde["y"] - 2)
assert volta and volta["arquivo"] in ("cap.tex", "main.tex"), volta
print("synctex:", onde, volta)

# erro aponta arquivo e linha
api.ler("cap.tex")
api.rascunho("cap.tex", "\\section{A}\n\\naoexiste\n", 3)
r = api.compilar("main.tex")
assert any(e["arquivo"] == "cap.tex" and e["linha"] == 2 and e["dica"] == r"Comando desconhecido: \naoexiste"
           for e in r["erros"]), r["erros"]
assert "main.pdf" not in api.projeto()["arquivos"]

# nome químico desconhecido avisa em toda compilação, não só na primeira
api.rascunho("cap.tex", "\\quimica{xyzabc}\n", 4)
for _ in range(2):
    assert any("xyzabc" in e["msg"] for e in api.compilar("main.tex")["erros"])

# nada escapa do projeto
for ruim in ("../x.tex", "C:/Windows/x.tex"):
    try:
        api.criar(ruim)
    except ValueError:
        continue
    raise AssertionError(ruim)
with zipfile.ZipFile(tmp / "mau.zip", "w") as z:
    z.writestr("../fora.txt", "x")
try:
    ed.extrair_zip(tmp / "mau.zip", proj)
    raise AssertionError("zip escapou")
except ValueError:
    assert not (tmp / "fora.txt").exists()

api.apagar("cap.tex")
assert not (proj / "cap.tex").exists() and list((proj / ".historico" / "lixeira").iterdir())
# rascunho atrasado não passa por cima do novo
api.ler("main.tex")
api.rascunho("main.tex", "novo\n", 20)
api.rascunho("main.tex", "velho\n", 19)
api.gravar_pendente()
assert api.ler("main.tex")["texto"] == "novo\n"

# todos os modelos compilam, por "Novo projeto"
for i, modelo in enumerate(ed.MODELOS):
    api._escolher = lambda *a, **k: str(tmp)
    assert api.novo_projeto(f"m{i}", modelo)["nome"] == f"m{i}"
    r = api.compilar("main.tex")
    assert "pdf" in r and not [e for e in r["erros"] if e["tipo"] == "erro"], (modelo, r["erros"])
    assert not [a for a in api._raiz.glob("quimica.tex") if r"\endcsname{\textbf{[verifique" in a.read_text("utf-8")], modelo

# importar .zip
with zipfile.ZipFile(tmp / "gravitacao.zip", "w") as z:
    z.writestr("main.tex", ed.MODELOS["Em branco"])
    z.writestr("img/a.txt", "x")
destinos = iter([str(tmp / "gravitacao.zip"), str(tmp)])
api._escolher = lambda *a, **k: next(destinos)
assert api.importar_zip()["arquivos"] == ["main.tex", "img/a.txt"]

# .zip inválido avisa e não deixa pasta para trás
(tmp / "ruim.zip").write_text("nada")
destinos = iter([str(tmp / "ruim.zip"), str(tmp)])
try:
    api.importar_zip()
    raise AssertionError("zip inválido passou")
except ValueError:
    assert not (tmp / "ruim").exists()

# renomear só a caixa funciona; por cima de outro arquivo, não
assert "Main.tex" in api.renomear("main.tex", "Main.tex")["arquivos"]
try:
    api.renomear("Main.tex", "img/a.txt")
    raise AssertionError("renomeou por cima")
except ValueError:
    pass

# ortografia: plural, verbo, hífen, maiúscula; sugestão certa primeiro; palavra aprendida fica
certas = "ligações compararemos fazê-lo Química palavra-chave ésteres nucleófilos".split()
assert api.erradas(certas + ["quimica", "concentracao", "cazas"]) == ["quimica", "concentracao", "cazas"]
assert [api.sugestoes(p)[0] for p in ("quimica", "concentracao", "Reacao", "excessão")] == \
    ["química", "concentração", "Reação", "exceção"]
api.aprender("Xilofen")
assert not ed.Api().erradas(["xilofen", "Xilofen"])

# corretor desligado continua desligado ao reabrir
assert api.corretor() is True and api.corretor(False) is False
assert ed.Api().corretor() is False

# cor e tema ficam salvos; valor inválido não entra
assert api.aparencia() == {"cor": 0, "tema": "windows"}
assert api.aparencia(4) == {"cor": 4, "tema": "windows"} and api.aparencia(None, "escuro") == {"cor": 4, "tema": "escuro"}
assert api.aparencia(9, "x") == ed.Api().aparencia() == {"cor": 4, "tema": "escuro"}
assert not ed.tema_claro("escuro") and ed.tema_claro("claro")

# \usepackage que falta entra sozinho: só o que o LaTeX não reconheceu, antes do hyperref
for texto, linha in (("\\documentclass{a}\n\\begin{document}", 1), ("\\documentclass{a}\n\\usepackage{b}\n\\usepackage[x,\ny]{c}\n\\begin{document}", 4),
                     ("\\documentclass{a}\n\\usepackage{b}\n\\usepackage{hyperref}\n\\begin{document}", 2), ("% \\begin{document}\nsem", None),
                     ("\\documentclass{a} \\begin{document}", None)):
    assert ed.linha_do_pacote(texto) == linha, (texto, ed.linha_do_pacote(texto))
pac = tmp / "pacotes"
pac.mkdir()
(pac / "main.tex").write_bytes(b"\\documentclass{article}\r\n\\usepackage[T1]{fontenc}\r\n\\begin{document}\r\n\\input{cap}\r\n\\end{document}\r\n")
(pac / "cap.tex").write_text(r"""$\frac{\text{a}}{2}$ \textcolor{red}{oi} \quimica{etanol} \ce{H2O} $\mathbb{R}$ \naoexiste
$\begin{cases} a \\ b \end{cases}$ \verdadeinexistente{x}
""", encoding="utf-8")
api = ed.Api(str(pac))
real = ed.falta_para
ed.falta_para = lambda p: p if p == "xcolor" else real(p)      # finge que falta o xcolor
r = api.compilar("cap.tex")
assert r["principal"] == "main.tex" and set(r["faltam"]) == {r"\usepackage{amsmath}", r"\usepackage[version=4]{mhchem}", r"\usepackage{amssymb}",
    r"\usepackage{chemfig}", r"\input{quimica}"} and r["faltam"][-1] == r"\input{quimica}", r["faltam"]
assert any("xcolor, que não está instalado" in e["dica"] for e in r["erros"])
assert api.adicionar_pacotes("main.tex", r["faltam"]) and b"\n\n" not in (pac / "main.tex").read_bytes()
r = api.compilar("cap.tex")
assert not r["faltam"] and {e["dica"] for e in r["erros"] if e["tipo"] == "erro"} == \
    {r"Comando desconhecido: \naoexiste", r"Comando desconhecido: \verdadeinexistente"}, r["erros"]

# colar imagem: ao lado do principal, sem sobrescrever, e compila
import base64
png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
assert [api.colar_imagem(png, "image/png", "cap.tex") for _ in range(2)] == ["imagens/figura-1.png", "imagens/figura-2.png"]
assert (pac / "imagens/figura-1.png").read_bytes() == base64.b64decode(png)
try:
    api.colar_imagem(png, "image/webp", "cap.tex")
    raise AssertionError("aceitou webp")
except ValueError:
    pass

# arquivo preso pelo LaTeX: espera sem perder o rascunho nem repetir a versão; preso por outro programa: avisa
preso = tmp / "preso"
preso.mkdir()
(preso / "main.tex").write_text("antes\n", encoding="utf-8")
(preso / "quimica.tex").write_text("% Gerado pelo QuimTex. Edite os comandos no arquivo de origem.\n", encoding="utf-8")
api = ed.Api(str(preso))
assert api.projeto()["arquivos"] == ["main.tex"]                                    # quimica.tex gerado não aparece
(preso / "quimica.tex").write_text("meu\n", encoding="utf-8")
assert "quimica.tex" in api.projeto()["arquivos"]
api.ler("main.tex")
api.rascunho("main.tex", "depois\n", 1)
with open(preso / "main.tex"):
    with api._compilando:
        assert api.gravar_pendente() == api.gravar_pendente(True) == {"ocupado": "main.tex"}
    try:
        api.gravar_pendente()
        raise AssertionError("não avisou")
    except ValueError as e:
        assert "outro programa" in str(e)
assert api.gravar_pendente() == {"ok": True} and (preso / "main.tex").read_text("utf-8") == "depois\n"
assert len(api.historico("main.tex")) == 1 and not list(preso.glob("*.folha-tmp"))
print("tudo ok")
