# Ajoute le manuel de Français de Terminale (annales BAC 2005-2014 + cours) au corpus SANS toucher au reste. Idempotent.
# Lit les textes déjà reconnus (OCR, tableaux séparés par colonnes) dans tools/topchrono_ocr/ (un fichier par page du PDF).
# Ne lance jamais build_corpus.py. Le nom du livre n'est écrit nulle part dans le corpus (l'élève ne doit pas le voir).
import json, re, sys, unicodedata
from pathlib import Path
ICI = Path(__file__).resolve().parent.parent
OCR = Path(__file__).resolve().parent / "topchrono_ocr"
MARQUES = ("Top Chrono", "Français Terminale 2015/")
NOTE = "[Texte lu par reconnaissance de caractères : de petites fautes de lecture sont possibles.]\n"
BIOS = {5: "Aimé Césaire", 29: "Bernard Zadi Zaourou", 43: "Amadou Koné", 80: "Paul Adiapa Ahizi", 120: "Cheikh Hamidou Kane", 127: "Ahmadou Kourouma", 145: "Amadou Hampâté Bâ", 157: "Léon Gontran Damas"}
# (début, fin, titre) ; les pages de biographie sont rangées à part
COURS = [
    (7, 7, "Notions de littérature : qu'est-ce que la littérature ?"),
    (8, 11, "Notions de littérature : les différentes formes de la littérature (orale et écrite, conte, mythe, légende, négritude)"),
    (12, 17, "Les genres littéraires : le roman (romans de contestation, satire sociale, roman ivoirien)"),
    (18, 22, "Les genres littéraires : le théâtre (tendances, théâtre populaire, structure d'une pièce)"),
    (23, 28, "Les genres littéraires : la poésie (le poète, les courants poétiques, la poésie africaine)"),
    (30, 40, "La poésie : versification (vers, strophes, rimes, rythme, sonorités)"),
    (41, 41, "Les autres genres littéraires"),
    (44, 51, "Le résumé de texte argumentatif : définition, qualités et règles (restituer, supprimer, reformuler)"),
    (52, 53, "Le résumé de texte argumentatif : la production écrite"),
    (54, 58, "Le résumé de texte argumentatif : cas pratique corrigé"),
    (59, 63, "Le résumé de texte argumentatif : sujets d'auto-évaluation"),
    (64, 68, "Le commentaire composé : définition, présentation, centres d'intérêt"),
    (69, 69, "Le commentaire composé : élaboration du plan et rédaction"),
    (70, 75, "Le commentaire composé : cas pratique n°1"),
    (76, 82, "Le commentaire composé : cas pratique n°2 (introduction)"),
    (83, 85, "Le commentaire composé : cas pratique n°3"),
    (86, 97, "Le commentaire composé : sujets d'auto-évaluation"),
    (98, 99, "La dissertation littéraire : définition, introduction et problème posé"),
    (100, 103, "La dissertation littéraire : les différents types de plans (dialectique, explicatif, inventaire, comparatif)"),
    (104, 106, "La dissertation littéraire : conseils pratiques (introduction, développement, conclusion)"),
    (107, 114, "La dissertation littéraire : cas pratiques (problématisation et exemples de plans)"),
    (115, 119, "La dissertation littéraire : thèmes et citations (rôle de l'écrivain, fonctions de la littérature)"),
    (121, 126, "La dissertation littéraire : sujets d'auto-évaluation"),
    (146, 152, "Culture littéraire : les figures de style"),
    (153, 155, "Culture littéraire : les tonalités littéraires"),
    (156, 156, "Culture littéraire : les connecteurs logiques"),
    (158, 161, "Culture littéraire : histoire des mouvements littéraires (négritude, romantisme, lumières…)"),
]
OEUVRES = (129, 144)
SERIES = "Séries A, B, C, D, E, H"
SUJETS = [  # (numéro, début, fin, corrigé ou None, étiquette)
    (1, 163, 167, (211, 224), "2014"), (2, 168, 171, (225, 239), "2013"), (3, 172, 175, (240, 254), "2012"),
    (4, 176, 180, (255, 268), "2011"), (5, 181, 185, (269, 283), "2010"), (6, 186, 189, (284, 295), "2009"),
    (7, 190, 192, (296, 308), "2008"), (8, 193, 197, (309, 323), "2007"), (9, 198, 202, None, "2006"),
    (10, 203, 207, None, "2005"), (11, 208, 210, (324, 332), "2014 Niger"),
]
EPREUVES = (("PREMI", "résumé de texte argumentatif"), ("DEUXI", "commentaire composé"), ("TROISI", "dissertation littéraire"))

def fold(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
def page(i):
    f = OCR / ("p-%03d.txt" % i)
    return f.read_text(encoding="utf8") if f.exists() else ""
def nettoyer(t):
    out = []
    for l in t.splitlines():
        s = l.strip()
        if not s: out.append(""); continue
        if re.fullmatch(r"\d{1,3}", s) or re.search(r"TOP\s*Chrono\s*Fran|Edition\s*2015|CamScanner", s, re.I): continue
        lettres = sum(c.isalpha() for c in s)
        if len(s) < 4 and lettres < len(s): continue
        if len(s) >= 6 and lettres < 0.45 * len(s) and not re.search(r"\d", s): continue
        out.append(re.sub(r"[ \t]+", " ", s))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
def purge(t):
    t = re.sub(r"(?im)^.*\b(top\s*chrono|topmatrice|[ée]ditions?\s+matrice|d[ée]p[ôo]t l[ée]gal)\b.*$", "", t)
    return re.sub(r"\n{3,}", "\n\n", t)
def texte(d, f, sauf=()):
    return purge("\n\n".join(nettoyer(page(i)) for i in range(d, f + 1) if i not in sauf)).strip()
def titre_de_ligne(l):
    l = l.strip()
    if not (4 <= len(l) <= 80): return None
    if re.match(r"^(\d{1,2}(-\d+)?\.|[IVX]{1,4}\.|[A-D]\.)\s+\S", l) and not l.endswith((",", ";")): return re.sub(r"\s+", " ", l).strip(" .:")
    if re.match(r"^(Cas pratique|Texte\s*\d|Sujet|SUJETS|Savoir plus|Conseils)", l, re.I): return re.sub(r"\s+", " ", l).strip(" .:")
    if sum(c.isupper() for c in l) > 0.8 * sum(c.isalpha() for c in l) and sum(c.isalpha() for c in l) >= 10: return l.capitalize().strip(" .:")
    return None
def morceaux(t, taille=2300):
    paras = [p for p in re.split(r"\n\s*\n", t) if p.strip()]
    res, cur = [], ""
    for p in paras:
        while len(p) > taille * 1.4:
            k = p.rfind(". ", 0, taille); k = k + 1 if k > 800 else taille
            if cur: res.append(cur); cur = ""
            res.append(p[:k]); p = p[k:].lstrip()
        if len(cur) + len(p) > taille and cur: res.append(cur); cur = ""
        cur = (cur + "\n\n" + p) if cur else p
    if cur: res.append(cur)
    return res

rows = [json.loads(l) for l in open(ICI / "corpus.jsonl", encoding="utf8")]
rows = [r for r in rows if not any(m in r.get("source", "") for m in MARQUES)]
nid = max(r["id"] for r in rows) + 1
ajout = {"cours": 0, "sujet": 0, "sujet_corrige": 0}
def ajouter(lecon, source, typ, t, indice=True, taille=2300):
    global nid
    ms = morceaux(t, taille)
    for k, m in enumerate(ms, 1):
        h = None
        if indice:
            for l in m.splitlines():
                h = titre_de_ligne(l)
                if h: break
        lec = lecon + (" – " + h if h and fold(h) not in fold(lecon) else "") + (" (partie %d/%d)" % (k, len(ms)) if len(ms) > 1 else "")
        rows.append({"matiere": "Français", "discipline": "Français", "niveau": "Terminale", "lecon": lec, "type": typ, "source": source, "texte": NOTE + m, "id": nid})
        nid += 1; ajout[typ] += 1

# 1. cours et méthodologie
for d, f, titre in COURS:
    ajouter(titre, "Manuels/Français Terminale 2015/%s.pdf" % titre, "cours", texte(d, f, BIOS))
# 2. fiches auteurs
for p, nom in BIOS.items():
    ajouter("Fiche auteur : " + nom, "Manuels/Français Terminale 2015/Fiche auteur %s.pdf" % nom, "cours", texte(p, p), indice=False)
# 3. œuvres : une entrée par œuvre
lignes = []
for i in range(OEUVRES[0], OEUVRES[1] + 1):
    lignes += nettoyer(page(i)).splitlines()
CATS = [("roman", "africaine"), ("poésie", "africaine"), ("théâtre", "africaine"), ("roman", "française"), ("poésie", "française"), ("théâtre", "française")]
CORR = [("Camara Lave", "Camara Laye"), ("Ovono", "Oyono"), ("Une vie de bov", "Une vie de boy"), ("Achehé", "Achebe"), ("Nisérial", "Nigéria)"), ("ambi üe", "ambiguë"),
        ("Cheikh amidou", "Cheikh Hamidou"), ("Maïmouns * Ahdnulave Sadii", "Maïmouna : Abdoulaye Sadji"), ("Olympe Béli Onenim Dani", "Olympe Bhêly-Quénum (Bénin)"),
        ("Ivairei", "Ivoire)"), ("Ivoire!", "Ivoire)"), ("Julien Stendhat", "Stendhal"), ("Pierre Boule", "Pierre Boulle"), ("Nicolas Boucan", "Nicolas Boileau"), ("Joachim du Bellav", "Joachim du Bellay"), ("Mandé-Alpha Diarra", "Mandé Alpha Diarra")]
RE_NUM = re.compile(r"^\s*(\d{1,2})[.,]?\s+(\S.{2,100})$")
oeuvres, cur, cat, dernier = [], None, 0, 0
L = [x for x in lignes]
i = 0
while i < len(L):
    l = L[i]; i += 1
    for a_, b_ in CORR: l = l.replace(a_, b_)
    m = RE_NUM.match(l)
    entete = m and not (m.group(2).strip().upper() == m.group(2).strip() and len(m.group(2)) < 30)
    if m and entete and not re.match(r"(?i)(th[eè]mes?|r[ée]sum[ée]|commentaire)\b", m.group(2)) and (re.search(r"[:(]", m.group(2)) or (i < len(L) and re.search(r"(?i)th[eè]mes?|r[ée]sum", " ".join(L[i:i + 3])))):
        n = int(m.group(1)); txt = m.group(2).strip()
        if n == 1 and dernier >= 2 and cat < len(CATS) - 1: cat += 1
        dernier = n
        while txt.count("(") > txt.count(")") and i < len(L) and len(L[i]) < 45 and ":" not in L[i] and not re.match(r"(?i)th[eè]me", L[i]):
            txt += " " + L[i].strip(); i += 1
        if txt.rstrip().endswith(":") and i < len(L): txt = txt.rstrip() + " " + L[i].strip(); i += 1
        for a_, b_ in CORR: txt = txt.replace(a_, b_)
        p, c = txt.find("("), txt.find(":")
        if p != -1 and (c == -1 or p < c): titre, auteur = txt[:p], txt[p:]
        elif c != -1: titre, auteur = txt[:c], txt[c + 1:]
        else: titre, auteur = txt, ""
        auteur = re.split(r"\s\|\s|\s-\s", auteur)[0]; auteur = re.sub(r"\s+(EE|E|\|)$", "", auteur.strip(" ()")).strip()
        if auteur.count("(") > auteur.count(")"): auteur += ")"
        if auteur.count(")") > auteur.count("("): auteur = auteur.rstrip(")").strip()
        cur = {"titre": titre.strip(" .:"), "auteur": auteur, "genre": CATS[cat][0], "origine": CATS[cat][1], "corps": []}
        oeuvres.append(cur); continue
    if cur is not None: cur["corps"].append(l)
def propre(a): return re.sub(r"\s+", " ", a).strip()
ETIQ = {("roman", "africaine"): "roman africain", ("roman", "française"): "roman français", ("poésie", "africaine"): "recueil de poèmes africain", ("poésie", "française"): "recueil de poèmes français",
        ("théâtre", "africaine"): "pièce de théâtre africaine", ("théâtre", "française"): "pièce de théâtre française"}
for o in oeuvres:
    corps = "\n".join(o["corps"]).strip()
    if len(corps) < 40: continue
    a = propre(o["auteur"]); label = ETIQ[(o["genre"], o["origine"])]
    lec = "Résumé de l'œuvre (%s) : %s – %s" % (label, o["titre"], a)
    texte_o = "Œuvre : %s\nAuteur : %s\nGenre : %s\n\n%s" % (o["titre"], a, label, corps)
    ajouter(lec, "Manuels/Français Terminale 2015/Œuvres/%s.pdf" % o["titre"], "cours", texte_o, indice=False, taille=3500)
# listes d'œuvres par genre (pour « quelles œuvres… ? »)
for g, nom in (("roman", "romans"), ("poésie", "recueils de poèmes"), ("théâtre", "pièces de théâtre")):
    for orig in ("africaine", "française"):
        L2 = ["- %s : %s" % (o["titre"], propre(o["auteur"])) for o in oeuvres if o["genre"] == g and o["origine"] == orig and len("\n".join(o["corps"])) >= 40]
        if L2: ajouter("Liste des œuvres à connaître pour le BAC : les %s %s" % (nom, ("africaines" if g == "théâtre" else "africains") if orig == "africaine" else ("françaises" if g == "théâtre" else "français")), "Manuels/Français Terminale 2015/Œuvres/Liste %s %s.pdf" % (nom, orig), "cours",
                      "Les %s (littérature %s) à connaître pour l'épreuve de français :\n" % (nom, orig) + "\n".join(L2), indice=False)
# 4. sujets et corrigés du BAC
def epreuves(t):
    """coupe le texte en (épreuve, texte) selon PREMIER / DEUXIEME / TROISIEME SUJET (tolère les fautes de lecture)"""
    pts = sorted((m.start(), k) for k, pre in enumerate(("remi", "euxi", "roisi")) for m in re.finditer(r"(?im)^\W*\w?%s\w*\W*\s*suj" % pre, t))
    # un seul repère par épreuve (le premier)
    vus, pts2 = set(), []
    for pos, k in pts:
        if k not in vus: vus.add(k); pts2.append((pos, k))
    pts = sorted(pts2)
    if not pts: return [(None, t)]
    res = []
    if pts[0][1] > 0 and pts[0][0] > 200: res.append((EPREUVES[0][1], t[:pts[0][0]]))
    for j, (pos, k) in enumerate(pts):
        fin = pts[j + 1][0] if j + 1 < len(pts) else len(t)
        res.append((EPREUVES[k][1], t[(0 if (j == 0 and pts[0][1] == 0) else pos):fin]))
    return res
for num, d, f, corr, etiq in SUJETS:
    lib = "BAC %s – %s – Français" % (etiq, SERIES)
    base = "BAC/Français Terminale 2015/Examen %d – BAC %s" % (num, etiq)
    typ = "sujet_corrige" if corr else "sujet"
    for ep, t in epreuves(texte(d, f)):
        ajouter(lib + " – Sujet" + (" : " + ep if ep else ""), base + " – sujets.pdf", typ, t, indice=False, taille=2600)
    if corr:
        for ep, t in epreuves(texte(*corr)):
            ajouter(lib + " – Corrigé" + (" : " + ep if ep else ""), base + " – corrigé.pdf", "sujet_corrige", t, indice=False, taille=2600)
with open(ICI / "corpus.jsonl", "w", encoding="utf8") as fh:
    for r in rows: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
print(ajout, "; corpus :", len(rows), "extraits ;", len(oeuvres), "œuvres repérées")
