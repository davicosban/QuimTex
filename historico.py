"""Versões UTF-8 com checkpoints completos e diferenças comprimidas."""
import json
import re
import time
import zlib
from pathlib import Path
from tempfile import NamedTemporaryFile

ID = re.compile(r"\d{8}-\d{6}(?:-\d+)?")
INTERVALO = 12


def listar(pasta):
    return sorted((v.stem for v in pasta.glob("*") if v.suffix in (".txt", ".fh") and ID.fullmatch(v.stem)), reverse=True)


def ler(pasta, nome, nivel=0):
    if not ID.fullmatch(nome) or nivel >= INTERVALO:
        raise ValueError("Referência inválida no histórico.")
    caminho = pasta / (nome + ".fh")
    if not caminho.exists():
        with (pasta / (nome + ".txt")).open(encoding="utf-8-sig", newline="") as f:
            return f.read()
    dados = json.loads(zlib.decompress(caminho.read_bytes()))
    if "texto" in dados:
        return dados["texto"]
    base = ler(pasta, dados["base"], nivel+1)
    return base[:dados["inicio"]] + dados["meio"] + base[len(base)-dados["fim"]:]


def codificar(dados):
    return zlib.compress(json.dumps(dados, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 3)


def guardar(pasta, texto, sempre):
    pasta.mkdir(parents=True, exist_ok=True)
    ids = listar(pasta)
    nome = time.strftime("%Y%m%d-%H%M%S")
    if nome in ids:
        nome += f"-{time.time_ns()}"
    if ids:
        try:
            if ler(pasta, ids[0]) == texto:
                return                              # nova tentativa de salvar não repete a versão
        except (OSError, ValueError, KeyError, TypeError, zlib.error):
            pass
        base = ids[0]
        anterior = pasta / (base + ".fh")
        if not anterior.exists():
            anterior = pasta / (base + ".txt")
        if not sempre and time.time() - anterior.stat().st_mtime < 120:
            return
    dados = codificar({"texto": texto})
    if ids and len(texto) > 512 and anterior.suffix == ".fh":
        try:
            nivel = json.loads(zlib.decompress(anterior.read_bytes())).get("nivel", 0) + 1
            if nivel < INTERVALO:
                antes = ler(pasta, base)
                i = j = 0
                limite = min(len(antes), len(texto))
                while i < limite and antes[i] == texto[i]:
                    i += 1
                while j < limite-i and antes[-j-1] == texto[-j-1]:
                    j += 1
                delta = codificar(dict(base=base, inicio=i, fim=j, meio=texto[i:len(texto)-j], nivel=nivel))
                if len(delta) < len(dados):
                    dados = delta
        except (OSError, ValueError, KeyError, TypeError, zlib.error):
            pass  # Uma versão antiga danificada não impede criar o próximo checkpoint.
    with NamedTemporaryFile(dir=pasta, delete=False) as f:
        f.write(dados)
    Path(f.name).replace(pasta / (nome + ".fh"))
