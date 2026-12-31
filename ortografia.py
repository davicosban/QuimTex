"""Corretor ortográfico: lê o dicionário VERO (formato Hunspell) de dicionario/ sem nenhum programa extra."""
import pathlib, re

PASTA = pathlib.Path(__file__).resolve().parent / "dicionario"
LETRAS = "aáàãâbcçdeéêfghiíjklmnoóõôpqrstuúüvwxyz"
PARECIDAS = {c: g for g in ("aáàãâ", "eéê", "ií", "oóõô", "uúü", "cç") for c in g}
PROIBIDA = "ý"


class Dicionario:
    def __init__(self, pessoal):
        self._pessoal = pessoal
        self._minhas = set(pessoal.read_text("utf-8").split()) if pessoal.exists() else set()
        self._raizes = {}                           # palavra -> marcas (cada letra é uma regra)
        with open(PASTA / "pt_BR.dic", encoding="utf-8-sig") as f:
            next(f)                                 # a primeira linha é a contagem
            for linha in f:
                palavra, _, marcas = linha.strip().partition("/")
                self._raizes[palavra] = self._raizes.get(palavra, "") + marcas
        for palavra in (PASTA / "extra.txt").read_text("utf-8").split():      # química que falta no VERO
            self._raizes.setdefault(palavra, "")
        # terminação (ou começo) que a regra põe -> [(marca, o que ela tirou, condição)]
        self._sufixos, self._prefixos, self._quebras, self._trocas = {}, {}, [], []
        with open(PASTA / "pt_BR.aff", encoding="utf-8-sig") as f:
            for linha in f:
                p = linha.split()
                if len(p) >= 5 and p[0] in ("SFX", "PFX"):
                    _, marca, tira, poe, cond = p[:5]
                    regras, molde = (self._sufixos, "(?:%s)$") if p[0] == "SFX" else (self._prefixos, "^(?:%s)")
                    poe = poe.partition("/")[0]
                    regras.setdefault("" if poe == "0" else poe, []).append(
                        (marca, "" if tira == "0" else tira, molde % cond))
                elif len(p) == 2 and p[0] == "BREAK" and "-" in p[1]:
                    self._quebras.append(re.compile(p[1]))
                elif len(p) == 3 and p[0] == "REP":     # confusões comuns: ss/ç, s/z...
                    self._trocas.append((p[1], p[2].replace("_", " ")))

    def _raiz(self, palavra, marca=""):
        marcas = self._raizes.get(palavra)
        return marcas is not None and PROIBIDA not in marcas and marca in marcas

    def _por_sufixo(self, palavra, outra=""):
        """Alguma raiz com sufixo dá `palavra`? `outra`: marca de prefixo que a raiz também precisa ter."""
        for i in range(len(palavra) + 1):
            for marca, tira, cond in self._sufixos.get(palavra[i:], ()):
                base = palavra[:i] + tira
                if self._raiz(base, marca) and outra in self._raizes[base] and re.search(cond, base):
                    return True
        return False

    def _exata(self, palavra):
        if palavra in self._raizes:
            return self._raiz(palavra)
        if self._por_sufixo(palavra):
            return True
        for i in range(1, len(palavra)):
            for marca, tira, cond in self._prefixos.get(palavra[:i], ()):
                base = tira + palavra[i:]
                if re.search(cond, base) and (self._raiz(base, marca) or self._por_sufixo(base, marca)):
                    return True
        return False

    def conhece(self, palavra):
        if palavra.lower() in self._minhas:
            return True
        formas = {palavra, palavra.lower()} if palavra[:1].isupper() else {palavra}
        if any(self._exata(f) for f in formas):
            return True
        for q in self._quebras:                     # "vice-reitor", "palavra-chave"
            m = q.search(palavra)
            if m and self.conhece((palavra[:m.start()] + palavra[m.end():])):
                return True
        return False

    def _trocar(self, p):
        return [p[:m.start()] + poe + p[m.end():] for tira, poe in self._trocas if tira in p
                for m in re.finditer(re.escape(tira), p)]

    def sugestoes(self, palavra, limite=6):
        p = palavra.lower()
        acentos = {p}                               # "concentracao" precisa de duas trocas
        for _ in range(2):
            acentos |= {w[:i] + c + w[i + 1:] for w in acentos for i in range(len(w))
                        for c in PARECIDAS.get(w[i], "")}
        partes = [(p[:i], p[i:]) for i in range(len(p) + 1)]
        # shortcut: além dos acentos, só um erro por palavra; trocar por distância 2 se faltar sugestão
        grupos = [sorted(acentos, key=lambda w: sum(a != b for a, b in zip(w, p))),
                  self._trocar(p),
                  [a + b[1] + b[0] + b[2:] for a, b in partes if len(b) > 1],
                  [a + b[1:] for a, b in partes if b],
                  [a + c + b for a, b in partes for c in LETRAS],
                  [a + c + b[1:] for a, b in partes if b for c in LETRAS]]
        achadas = []
        for candidata in (c for g in grupos for c in g):
            if candidata == p and candidata == palavra:
                continue
            for forma in (candidata, candidata.capitalize()):
                if forma not in achadas and self._exata(forma):
                    achadas.append(forma)
                    break
            if len(achadas) == limite:
                break
        if palavra[:1].isupper():
            achadas = [a[:1].upper() + a[1:] for a in achadas]
        return list(dict.fromkeys(achadas))

    def aprender(self, palavra):
        self._minhas.add(palavra.lower())
        self._pessoal.parent.mkdir(parents=True, exist_ok=True)
        with open(self._pessoal, "a", encoding="utf-8") as f:
            f.write(palavra.lower() + "\n")
