"""Operações locais de projeto. Não inclui o histórico privado em cópias e ZIPs."""
import difflib
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

import webview
import compilador
from quimica.fontes import TOKEN, fontes


def conteudo(raiz, auxiliares=False):
    for base, dirs, nomes in os.walk(raiz):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("__pycache__", "node_modules")
                   and not (Path(base)/d).is_symlink() and not (Path(base)/d).is_junction()]
        for nome in nomes:
            f = Path(base)/nome
            if nome.startswith(".") or f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to(raiz):
                continue
            if nome.endswith((".folha-tmp", ".zip", ".synctex.gz", ".fls", ".fdb_latexmk", ".log", ".run.xml", ".bcf")):
                continue
            if not auxiliares and f.suffix in (".aux", ".out", ".toc", ".lof", ".lot", ".blg", ".nav", ".snm"):
                continue
            if f.suffix.lower() == ".pdf" and f.with_suffix(".tex").is_file():
                continue
            yield f, f.relative_to(raiz)


def copiar(raiz, destino, auxiliares=False):
    if destino.is_relative_to(raiz):
        raise ValueError("Escolha um destino fora do projeto.")
    for f, rel in conteudo(raiz, auxiliares):
        alvo = destino/rel
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, alvo)


def capitulos(p, raiz):
    if not p or not p.is_file():
        return {}
    nomes = {}
    for m in TOKEN.finditer(p.read_text('utf-8-sig', 'replace')):
        if m[0] == r'\end{document}':
            break
        if m['cmd'] == 'include':
            item = m['arg'].strip()
            if re.fullmatch(r'[\w ./-]+', item) and item:
                f = (p.parent / (item.removesuffix('.tex') + '.tex')).resolve()
                if f.is_relative_to(raiz) and f.is_file():
                    nomes[f.relative_to(raiz).as_posix()] = item
    return nomes


class Projetos:
    def preferencias(self, dados=None):
        with self._trava:
            if dados is not None:
                self._preferencias = dados
                self._gravar_estado()
            return self._preferencias

    def sessao(self, pasta, dados):
        with self._trava:
            if pasta == str(self._raiz) and dados != self._sessoes.get(pasta):
                self._sessoes[pasta] = dados
                self._gravar_estado()

    def _rascunho(self, rel):
        p = self._caminho(rel)
        return self._caminho(Path('.historico') / '.pendentes' / p.relative_to(self._raiz))

    def _recuperavel(self):
        pasta = self._caminho(".historico/.pendentes")
        if pasta.is_dir():
            for p in pasta.rglob("*"):
                rel = p.relative_to(pasta).as_posix()
                if rel in self._lista and p.is_file() and not p.is_symlink():
                    return rel
        return None

    def _remover_rascunho(self, rel):
        try:
            self._rascunho(rel).unlink(missing_ok=True)
        except OSError:
            pass  # Na próxima leitura, uma cópia idêntica também será ignorada.

    def comparar(self, rel, quando, atual):
        versao = self.versao(rel, quando)
        return '\n'.join(difflib.unified_diff(versao.split('\n'), atual.split('\n'),
                           fromfile='Versão selecionada', tofile='Atual', lineterm='', n=3))

    def organizar(self, pasta, acao, nome=''):
        with self._trava:
            if self._raiz or pasta not in self._recentes:
                raise ValueError("Volte aos projetos recentes.")
            if acao == 'fixar':
                if pasta in self._fixos:
                    self._fixos.remove(pasta)
                else:
                    self._fixos.append(pasta)
            else:
                raiz = Path(pasta).resolve()
                if not nome.strip(' .') or any(c in nome for c in '<>:"/\\|?*') or raiz == raiz.parent:
                    raise ValueError("Informe um nome de pasta válido.")
                nova = raiz.with_name(nome.strip(' .'))
                if nova.exists():
                    raise ValueError("Já existe uma pasta com esse nome.")
                if acao == 'duplicar':
                    with tempfile.TemporaryDirectory(dir=raiz.parent, prefix='.quimtex-') as tmp:
                        destino = Path(tmp)/'copia'
                        destino.mkdir()
                        copiar(raiz, destino)
                        destino.rename(nova)
                    self._recentes.insert(0, str(nova))
                elif acao == 'renomear':
                    raiz.rename(nova)
                    for lista in (self._recentes, self._fixos):
                        if pasta in lista:
                            lista[lista.index(pasta)] = str(nova)
                    for mapa in (self._sessoes, self._principais):
                        if pasta in mapa:
                            mapa[str(nova)] = mapa.pop(pasta)
                else:
                    raise ValueError("Operação desconhecida.")
            self._gravar_estado()
            return self.projeto()

    def exportar_zip(self):
        raiz = self._raiz
        destino = self._escolher(webview.FileDialog.SAVE, directory=str(raiz.parent),
                                 save_filename=raiz.name+'.zip', file_types=('ZIP (*.zip)',))
        if not destino:
            return False
        alvo = Path(destino)
        if alvo.suffix.lower() != '.zip':
            raise ValueError("Use a extensão .zip.")
        with tempfile.NamedTemporaryFile(dir=alvo.parent, suffix='.zip', delete=False) as tmp:
            nome = Path(tmp.name)
        try:
            with zipfile.ZipFile(nome, 'w', compression=zipfile.ZIP_DEFLATED) as pacote:
                for f, rel in conteudo(raiz):
                    pacote.write(f, rel.as_posix())
            nome.replace(alvo)
        finally:
            nome.unlink(missing_ok=True)
        return True

    def definir_principal(self, rel):
        with self._compilando, self._trava:
            if rel:
                p = self._caminho(rel)
                if p.suffix.lower() != '.tex' or not re.search(r'^[^%\n]*\\documentclass', p.read_text('utf-8-sig'), re.M):
                    raise ValueError(r'Escolha um arquivo .tex com \documentclass.')
            self._principais[str(self._raiz)] = rel
            self._principal = self._ultima = None
            self._gravar_estado()
            return self.projeto()

    def opcoes_capitulo(self, ativo):
        return list(capitulos(self._achar_principal(ativo), self._raiz))

    def _capitulo(self, ativo, rel, erros_do_log):
        p = self._achar_principal(ativo)
        nomes = capitulos(p, self._raiz)
        if rel not in nomes:
            raise ValueError(r'Escolha um capítulo ligado ao principal por \include.')
        # Trabalha em cópia descartável. Nem o fonte, nem o PDF completo são sobrescritos.
        with tempfile.TemporaryDirectory(prefix='quimtex-cap-') as tmp:
            raiz = Path(tmp).resolve()
            copiar(self._raiz, raiz, True)
            alvo = raiz/p.relative_to(self._raiz)
            texto = alvo.read_text('utf-8-sig')
            inicio = re.search(r'^[^%\n]*?(\\begin\{document\})',texto,re.M)
            if not inicio:
                raise ValueError(r'Falta \begin{document} no principal.')
            pre, sep, corpo = texto[:inicio.start(1)], inicio[1], texto[inicio.end(1):]
            pre = re.sub(r'\\includeonly\s*\{[^{}]*\}', '', pre)
            alvo.write_text(pre + r'\includeonly{' + nomes[rel] + '}' + sep + corpo, 'utf8')
            textos, usos, inclui = fontes(alvo, raiz)
            problemas = self._quimica().preparar(alvo, usos, inclui)
            if self._parar:
                return {'erros': [], 'log': '', 'parado': True}
            log, ok, motor = compilador.compilar(alvo, textos, self._rodar, lambda: self._parar)
            extra = ''.join(f'{u.arquivo.as_posix()}:{u.linha}: {msg}\n' for u,msg in problemas)
            erros = erros_do_log(extra+log, alvo.parent, raiz)
            r = dict(erros=erros, log=extra+log, parado=self._parar, motor=motor, capitulo=rel,
                     principal=p.relative_to(self._raiz).as_posix(), faltam=[], reutilizado=False)
            if ok and not self._parar:
                r['pdf'] = self._previa.publicar(alvo.with_suffix('.pdf'), raiz)
            return r

