"""Biblioteca português -> inglês para o OPSIN.
Para ensinar um nome novo, acrescente uma linha em NOMES: minúsculas e SEM acento.
"""
import json, re, unicodedata
from pathlib import Path

# Nomes usuais, que não seguem regra
NOMES = {
    # hidrocarbonetos e aromáticos
    "acetileno": "acetylene", "etileno": "ethylene", "propileno": "propene",
    "isobutano": "isobutane", "isopentano": "isopentane", "neopentano": "neopentane",
    "isopreno": "isoprene", "benzeno": "benzene", "tolueno": "toluene", "xileno": "xylene",
    "orto-xileno": "o-xylene", "meta-xileno": "m-xylene", "para-xileno": "p-xylene",
    "estireno": "styrene", "naftaleno": "naphthalene", "antraceno": "anthracene",
    "fenantreno": "phenanthrene", "cumeno": "cumene",
    # álcoois, fenóis, éteres
    "alcool metilico": "methanol", "alcool etilico": "ethanol", "alcool isopropilico": "propan-2-ol",
    "glicerina": "glycerol", "glicerol": "glycerol", "etilenoglicol": "ethylene glycol",
    "fenol": "phenol", "catecol": "catechol", "resorcinol": "resorcinol",
    "hidroquinona": "hydroquinone", "eter": "diethyl ether", "eter etilico": "diethyl ether",
    "eter dietilico": "diethyl ether", "anisol": "anisole",
    # aldeídos e cetonas
    "formol": "formaldehyde", "formaldeido": "formaldehyde", "acetaldeido": "acetaldehyde",
    "benzaldeido": "benzaldehyde", "vanilina": "vanillin", "acetona": "acetone",
    "acetofenona": "acetophenone", "benzofenona": "benzophenone",
    # ácidos
    "acido formico": "formic acid", "acido acetico": "acetic acid",
    "acido propionico": "propionic acid", "acido butirico": "butyric acid",
    "acido oxalico": "oxalic acid", "acido malonico": "malonic acid",
    "acido succinico": "succinic acid", "acido latico": "lactic acid",
    "acido citrico": "citric acid", "acido tartarico": "tartaric acid",
    "acido benzoico": "benzoic acid", "acido salicilico": "salicylic acid",
    "acido ftalico": "phthalic acid", "acido oleico": "oleic acid",
    "acido estearico": "stearic acid", "acido palmitico": "palmitic acid",
    "acido acetilsalicilico": "acetylsalicylic acid", "aspirina": "acetylsalicylic acid",
    "acido ascorbico": "ascorbic acid", "vitamina c": "ascorbic acid",
    "acido picrico": "picric acid",
    # nitrogenados e halogenados
    "anilina": "aniline", "ureia": "urea", "piridina": "pyridine", "pirrol": "pyrrole",
    "furano": "furan", "tiofeno": "thiophene", "imidazol": "imidazole", "purina": "purine",
    "pirimidina": "pyrimidine", "cafeina": "caffeine", "nicotina": "nicotine",
    "paracetamol": "paracetamol", "ibuprofeno": "ibuprofen",
    "tnt": "2,4,6-trinitrotoluene", "cloroformio": "chloroform", "iodoformio": "iodoform",
    "anidrido acetico": "acetic anhydride",
    # biomoléculas
    "glicose": "D-glucose", "frutose": "D-fructose",  
    "lactose": "lactose", "glicina": "glycine", "alanina": "alanine",
    "colesterol": "cholesterol",
}

PREFIXOS = "meth|eth|prop|but|pent|hex|hept|oct|non|dec|phen|benz|vin"

# Nomenclatura sistemática (IUPAC): aplicadas em ordem
REGRAS = [
    (r"^acido (.+)oico$", r"\1oic acid"),
    (r"cicloex", "ciclohex"), (r"cicloept", "ciclohept"),  # cicloexano
    (r"ciclo", "cyclo"), (r"cloro", "chloro"), (r"fluor(?!et)", "fluor"), (r"hidroxi", "hydroxy"),
    (r"terc-?", "tert-"), (r"naft", "naphth"), (r"tio(?=l)", "thio"),
    (r"fen(?=il|ol)", "phen"),
    (r"met(?=an|en|in|il|ox)", "meth"), (r"(?<!m)et(?=an|en|in|il|ox)", "eth"),
    (rf"({PREFIXOS})il", r"\1yl"), (r"alil", "allyl"), (r"oxi", "oxy"),
    # ésteres e haletos: "etanoato de metila", "cloreto de etila"
    (r"^(.+)ato de (.+)yla$", r"\2yl \1ate"),
    (r"^cloreto de (.+)yla$", r"\1yl chloride"), (r"^brometo de (.+)yla$", r"\1yl bromide"),
    (r"^iodeto de (.+)yla$", r"\1yl iodide"), (r"^fluoreto de (.+)yla$", r"\1yl fluoride"),
    (r"ano(?=di|tri)", "ane"),  # etanodioico
    (r"ano\b", "ane"), (r"eno\b", "ene"), (r"ino\b", "yne"), (r"ona\b", "one"),
    (r"amina\b", "amine"), (r"amida\b", "amide"), (r"nitrila\b", "nitrile"),
    (r"benzeno", "benzene"),
]

def sem_acento(nome):
    s = unicodedata.normalize("NFD", nome.lower().strip())
    return "".join(c for c in s if not unicodedata.combining(c))

def traduz(nome):
    s = sem_acento(nome)
    if s in NOMES:
        return NOMES[s]
    for antes, depois in REGRAS:
        s = re.sub(antes, depois, s)
    # OPSIN distingue descritores estereoquímicos de letras minúsculas.
    return re.sub(r"^(\([0-9rsez,]+\))(?=-)", lambda m: m[1].upper(), s)

# Cada linha tem nome sistemático, nome para o OPSIN, fórmula condensada e sinônimos.
FICHAS = {}
EXIBIR = {nome: nome for nome in NOMES}
for pt, en, condensada, *outros in json.loads(Path(__file__).with_name("compostos.json").read_text("utf-8-sig")):
    for variante in [pt, *outros]:
        chave = sem_acento(variante)
        NOMES.setdefault(chave, en)
        EXIBIR[chave] = variante
        FICHAS[chave] = (pt, condensada)
    FICHAS[sem_acento(en)] = (pt, condensada)
    for variante in [pt, *outros]:
        FICHAS[sem_acento(NOMES[sem_acento(variante)])] = (pt, condensada)
