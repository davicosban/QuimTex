"""Aviso de versão nova, sem usar a internet."""
import io
import json
from unittest import TestCase
from unittest.mock import patch

import versao


class TestVersao(TestCase):
    def nova(self, resposta, endereco="https://exemplo.invalid/versao.json"):
        conteudo = resposta if isinstance(resposta, bytes) else json.dumps(resposta).encode()
        with patch.object(versao, "ENDERECO", endereco), patch.object(versao, "VERSAO", "1.9"), \
                patch("urllib.request.urlopen", side_effect=lambda *a, **k: io.BytesIO(conteudo)) as abrir:
            return versao.nova(), abrir.called

    def test_aviso(self):
        link = "https://exemplo.invalid/q.zip"
        self.assertEqual(self.nova({"versao": "1.10", "link": link}), ({"versao": "1.10", "link": link}, True))
        for resposta in ({"versao": "1.9", "link": link}, {"versao": "1.8.5", "link": link}, {"versao": "2", "link": "file:///c:/x"},
                         {"versao": "x", "link": link}, {"versao": 2, "link": link}, {}, [], b"<html>"):
            self.assertEqual(self.nova(resposta), (None, True), resposta)
        self.assertEqual(self.nova({"versao": "2", "link": link}, ""), (None, False))      # desligado: nem consulta

    def test_sem_internet(self):
        with patch.object(versao, "ENDERECO", "https://exemplo.invalid"), patch("urllib.request.urlopen", side_effect=OSError):
            self.assertIsNone(versao.nova())
