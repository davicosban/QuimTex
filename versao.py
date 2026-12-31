"""Versão do QuimTex e o aviso de que saiu outra.

ENDERECO aponta para o versao.json do repositório; vazio, nada é consultado na internet. A cada entrega: mude VERSAO,
refaça o zip, publique-o em Releases e só então mude o número no versao.json.
"""
import json
import re
import urllib.request

VERSAO = "2026.12.31.1"
ENDERECO = "https://raw.githubusercontent.com/davicosban/QuimTex/main/versao.json"


def numeros(versao):
    if not re.fullmatch(r"v?\d+(\.\d+)*", versao):
        raise ValueError("Versão inválida.")
    return tuple(map(int, versao.lstrip("v").split(".")))


def nova():
    """{"versao", "link"} se saiu uma versão mais nova; None se não saiu, sem internet ou com o aviso desligado."""
    if not ENDERECO.startswith("https://"):
        return None
    try:
        with urllib.request.urlopen(ENDERECO, timeout=5) as r:
            dados = json.loads(r.read(4096))
        if numeros(dados["versao"]) > numeros(VERSAO) and dados["link"].startswith("https://"):
            return {"versao": dados["versao"], "link": dados["link"]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass                                      # sem internet o editor funciona igual; tenta de novo na próxima abertura
    return None
