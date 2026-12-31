"""Refaz web/miniaturas: os desenhos do painel Símbolos e a primeira página de cada modelo.

Só para quem desenvolve; rode ao mudar um modelo ou um desenho. Precisa do Pillow e do pdftoppm:
py -X utf8 miniaturas.py
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

# na tela o desenho encolhe: sem isto, as duas linhas de uma dupla viram uma
TRACO = r"\setchemfig{double bond sep=5pt, bond style={line width=0.9pt}}"
AQUI = Path(__file__).resolve().parent
DESTINO = AQUI / "web" / "miniaturas"
DESENHOS = {
    "estrutura": r"\quimica{ácido benzoico}", "completa": r"\estrutura{etino}", "bastao": r"\quimica{R-C(-R)-R}",
    "anel": r"\quimica{benzeno(2-R)(5-OH)}", "texto": r"\quimica{benzeno}[\LARGE Benzeno]", "lewis": r"\lewis{H2O}",
    "reacao": r"\reacao{eteno + H2O -> etanol}", "sn2": r"\mecanismo{HO^-@1 + H3C!1-@2Br!2}",
    "e2": r"\mecanismo{HO^-@1 + H!1-@2CH2-!2CH2-@3Br!3}", "adicao": r"\mecanismo{CH2=@1CH2 + H!1-@2Br!2}",
    "carbonila": r"\mecanismo{HO^-@1 + R-C!1(=@2O!2)-H}", "newman": r"\newman{CH3 H H / CH3 H H}",
    "fischer": r"\fischer{CHO, H-OH, CH2OH}", "cadeira": r"\cadeira{1-OH eq, 4-CH3 ax}",
}
MODELO_PARA_PDF = """
import base64, importlib.machinery, importlib.util, json, os, pathlib, sys
pasta = pathlib.Path(sys.argv[1])
parte, partes = int(sys.argv[4]), int(sys.argv[5])
os.environ["QUIMTEX_ESTADO"] = str(pasta / f"estado{parte}.json")
sys.path.insert(0, sys.argv[2])
carregador = importlib.machinery.SourceFileLoader("editor", sys.argv[2] + "/editor.pyw")
editor = importlib.util.module_from_spec(importlib.util.spec_from_loader("editor", carregador))
carregador.exec_module(editor)
for i, (nome, texto) in list(enumerate(editor.MODELOS.items()))[parte::partes]:
    projeto = pasta / f"m{i}"
    projeto.mkdir()
    (projeto / "main.tex").write_text(texto, "utf-8")
    api = editor.Api(str(projeto))
    r = api.compilar("main.tex")
    api._espera.encerrar()
    if "pdf" not in r: sys.exit(f"{nome}: {r['erros']}")
for chave, trecho in list(json.loads(sys.argv[3]).items())[parte::partes]:       # com o preâmbulo do último modelo
    (pasta / (chave + ".pdf")).write_bytes(base64.b64decode(api.desenho("main.tex", trecho)))
print(json.dumps(list(editor.MODELOS)))
"""


def slug(nome):
    sys.path.insert(0, str(AQUI))
    from quimica.nomes_pt import sem_acento
    return re.sub(r"\W+", "-", sem_acento(nome))


def imagem(pdf, dpi):
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", str(pdf), str(pdf.with_suffix(""))], check=True)
    return Image.open(pdf.with_suffix(".png")).convert("L")


def main():

    DESTINO.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        pasta = Path(d).resolve()
        processos = [subprocess.Popen([str(AQUI / "runtime/python/python.exe"), "-X", "utf8", "-c", MODELO_PARA_PDF, str(pasta), str(AQUI), json.dumps({c: TRACO + t for c, t in DESENHOS.items()}), str(n), "4"],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8") for n in range(4)]
        for p in processos:
            saida, erro = p.communicate()
            if p.returncode:
                sys.exit(erro[-1500:])
        for chave in DESENHOS:
            im = imagem(pasta / f"{chave}.pdf", 600)
            im = im.crop(ImageOps.invert(im).getbbox())
            im.thumbnail((1020, 360), Image.LANCZOS)
            im = im.filter(ImageFilter.MinFilter(3))               # engrossa as letras e as setas
            im.thumbnail((340, 120), Image.LANCZOS)                # o dobro do tamanho na tela
            preto = Image.new("LA", im.size, 0)                    # só o traço, transparente: a tela dá a cor do tema
            preto.putalpha(ImageOps.invert(im))
            preto.save(DESTINO / f"{chave}.png", optimize=True)
        for i, nome in enumerate(json.loads(saida.splitlines()[-1])):
            im = imagem(pasta / f"m{i}" / "main.pdf", 72)
            im.thumbnail((300, 420), Image.LANCZOS)
            im.quantize(16).save(DESTINO / f"modelo-{slug(nome)}.png", optimize=True)


if __name__ == "__main__":
    main()
