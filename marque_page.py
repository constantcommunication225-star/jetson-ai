# -*- coding: utf-8 -*-
"""Jetson AI – ajout A2 : le marque-page. Jetson AI retient, matière par matière, la leçon et la partie où la classe s'est arrêtée.
- L'élève met son marque-page à jour lui-même. Jetson AI n'avance JAMAIS tout seul à sa place.
- Si son professeur coche une leçon dans « Avancement », elle compte comme faite pour l'élève.
- Un exercice n'est proposé que si sa leçon (et sa partie) a déjà été faite.
Utilisé par emploi_du_temps.py ; ne s'installe pas séparément."""
import json, random, re, time
from pathlib import Path
import exercices_calcul

ICI = Path(__file__).resolve().parent
FIN = 99                    # partie = 99 : « toute la leçon est finie »
TABLES = """create table if not exists edt_marque(uid integer, matiere text, fil text, lecon text, titre text, partie integer, maj real, primary key(uid, matiere, fil));
create table if not exists edt_faites(uid integer, matiere text, lecon text, primary key(uid, lecon));
create table if not exists edt_pasvu(uid integer, ref text, toujours integer, primary key(uid, ref));"""
_P = json.loads((ICI / "programme_lecons.json").read_text(encoding="utf8"))
LECONS, CALCUL = _P["lecons"], _P["calcul"]
libre = lambda uid: None     # A18 : fiche du candidat libre
sql = None                  # donné par emploi_du_temps.brancher

def relier(g, OB, mini=6, morceaux=3):
    """A19 : les cours ajoutés dans corpus.jsonl entrent tout seuls dans le programme, pour les matières dont la liste des leçons n'était pas complète.
    Une vraie leçon est découpée en plusieurs morceaux (3 au moins) ; il faut 6 leçons au moins pour remplacer « compte dans ton livre »."""
    import collections, hashlib
    N = collections.Counter((d["niveau"], d["matiere"], d["lecon"].strip()) for d in g["DOCS"] if d["type"] == "cours"); faites = []
    for n in set(LECONS) | set(OB.INCOMPLET):
        for m in sorted(set(OB.INCOMPLET.get(n, ())) | {a for b, a, _ in N if b == n and a not in LECONS.get(n, {}) and a in g["MATIERES"] + ["Espagnol", "Allemand"]}):
            deja = LECONS.get(n, {}).get(m, []); K = {k for x in deja for k in x.get("k") or []}
            L = [t for t in g["lecons_programme"](n, m) if N[(n, m, t)] >= morceaux]
            if len(set(L) | K) < mini: continue
            V = {k: x for x in deja for k in x.get("k") or []}; R, vu = [], set()
            for t in L:
                x = V.get(t)
                if not x:
                    c = re.sub(r"^\s*(Th[eè]me|Chapitre|Le[cç]on)\s*\d+\s*[:.–-]?\s*", "", t).strip() or t; c = c.capitalize() if c.isupper() else c
                    x = {"id": "x" + hashlib.sha1(("%s|%s|%s" % (n, m, t)).encode()).hexdigest()[:10], "t": c, "k": [t]}
                if x["id"] not in vu: vu.add(x["id"]); R.append(x)
            LECONS.setdefault(n, {})[m] = R + [x for x in deja if x["id"] not in vu]
            if m in OB.INCOMPLET.get(n, ()): OB.INCOMPLET[n] = tuple(y for y in OB.INCOMPLET[n] if y != m)
            faites.append("%s %s (%d)" % (m, n, len(LECONS[n][m])))
    if faites: print("Jetson AI : leçons reliées depuis tes cours : %s." % ", ".join(faites))
def serie_va(S, serie): return not S or not serie or serie in S
def lecons(niveau, matiere, serie):
    """Leçons de la classe, dans l'ordre des cours. Sans série connue, la série est écrite à côté du titre."""
    L = []
    for x in LECONS.get(niveau, {}).get(matiere, []):
        S = x.get("s") or []
        if not serie_va(S, serie): continue
        t = x["t"] + (" (série %s)" % " et ".join(S) if S and not serie and len(S) < 3 else "")
        L.append({"id": x["id"], "f": x.get("f", ""), "t": t, "p": x.get("p") or [], "r": x.get("r", 0), "k": x.get("k") or []})
    return L
def du_prof(uid, matiere, L):
    """Leçons cochées comme faites par le professeur, dans une classe de cette matière que l'élève a rejointe."""
    try: T = {r[0] for r in sql("select a.lecon from avancement a join classe_eleves e on e.cid=a.cid join classes c on c.id=a.cid where e.uid=? and c.matiere=?", (uid, matiere)).fetchall()}
    except Exception: return set()
    return {x["id"] for x in L if T & set(x["k"])} if T else set()
def etat(uid, niveau, matiere, serie):
    L = lecons(niveau, matiere, serie); ids = {x["id"]: x for x in L}; prof = du_prof(uid, matiere, L)
    faites = {r[0] for r in sql("select lecon from edt_faites where uid=? and matiere=?", (uid, matiere)).fetchall()} & set(ids)
    M = {}
    for fil, lec, ti, pa in sql("select fil,lecon,titre,partie from edt_marque where uid=? and matiere=? order by maj desc", (uid, matiere)).fetchall():
        if lec and lec not in ids: continue          # l'élève a changé de classe ou de série : ancien marque-page ignoré
        x = ids.get(lec); fini_prof = lec in prof
        M[fil] = {"lecon": lec, "titre": x["t"] if x else ti, "partie": FIN if fini_prof else pa, "nom": "leçon à étudier" if x and pa == FIN and lec not in faites and not fini_prof and libre(uid) else nom_partie(x, FIN if fini_prof else pa), "prof": fini_prof}
    fils = list(dict.fromkeys(x["f"] for x in L)) or [""]
    for f in M:
        if f not in fils: fils.append(f)
    return {"L": L, "ids": ids, "faites": faites | prof, "prof": prof, "marques": M, "fils": fils}
def nom_partie(x, p):
    if p == FIN: return "leçon finie"
    if not p: return ""
    rom = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
    if x and x["p"] and not x["r"]: tete = "partie %d" % p
    else: tete = "grand %s" % (rom[p - 1] if p <= 10 else p)
    return tete + (" : " + x["p"][p - 1] if x and p <= len(x["p"]) else "")
def montrer(uid, niveau, matiere, serie):
    e = etat(uid, niveau, matiere, serie)
    return {"matiere": matiere, "fils": e["fils"], "marques": e["marques"], "lecons": [{"id": x["id"], "f": x["f"], "t": x["t"], "p": x["p"], "r": x["r"], "faite": x["id"] in e["faites"], "prof": x["id"] in e["prof"]} for x in e["L"]]}
def enregistrer(uid, niveau, matiere, serie, c):
    e = etat(uid, niveau, matiere, serie); fil = str(c.get("fil") or "")[:30]; lec = str(c.get("lecon") or "")[:20]; ti = re.sub(r"\s+", " ", str(c.get("titre") or "")).strip()[:120]
    if fil not in e["fils"]: return 400, {"error": "Choix invalide."}
    try: pa = int(c.get("partie") or 0)
    except Exception: pa = 0
    x = e["ids"].get(lec)
    if lec and not x: return 400, {"error": "Choisis une leçon de la liste."}
    if not lec and len(ti) < 3: return 400, {"error": "Choisis une leçon, ou écris son titre."}
    if x: fil = x["f"]
    maxi = len(x["p"]) if x and x["p"] else 10
    if pa != FIN and not 1 <= pa <= maxi: return 400, {"error": "Choisis la partie où vous vous êtes arrêtés."}
    F = c.get("faites")
    if isinstance(F, list):      # liste cochée par l'élève : remplace l'ancienne, pour ce cahier seulement
        F = {str(i) for i in F[:200]}
        for y in e["L"]:
            if y["f"] != fil: continue
            if y["id"] in F and y["id"] != lec: sql("insert or ignore into edt_faites(uid,matiere,lecon) values(?,?,?)", (uid, matiere, y["id"]))
            else: sql("delete from edt_faites where uid=? and lecon=?", (uid, y["id"]))
    if lec:
        if pa == FIN: sql("insert or ignore into edt_faites(uid,matiere,lecon) values(?,?,?)", (uid, matiere, lec))
        else: sql("delete from edt_faites where uid=? and lecon=?", (uid, lec))
    sql("insert or replace into edt_marque(uid,matiere,fil,lecon,titre,partie,maj) values(?,?,?,?,?,?,?)", (uid, matiere, fil, lec, "" if lec else ti, pa, time.time()))
    return 200, {"ok": True}

# ---------------- Choix des exercices ----------------
def candidats(uid, niveau, matiere, serie, fil, banque):
    """Tous les exercices permis aujourd'hui : [(genre, ref, difficulté, leçon, énoncé, corrigé ou fonction)].
    genre : 'jour' (partie du jour), 'lecon' (leçon en cours, parties déjà vues), 'revision' (leçon déjà faite ou acquis des années d'avant)."""
    e = etat(uid, niveau, matiere, serie); m = e["marques"].get(fil)
    pasvu = dict(sql("select ref,toujours from edt_pasvu where uid=?", (uid,)).fetchall()); C = []
    def genre(l, p):
        if not l: return "revision"
        if m and m["lecon"] in l:
            x = e["ids"][m["lecon"]]; q = p if 0 < p <= len(x["p"]) else FIN
            if m["partie"] == FIN: return "lecon"
            if q == m["partie"]: return "jour"
            if q < m["partie"]: return "lecon"
            return None
        return "revision" if e["faites"] & set(l) else None
    def garder(ref, l): return ref not in pasvu or (not pasvu[ref] and bool(e["faites"] & set(l)))
    for b in banque:
        if b["niveau"] != niveau or b["matiere"] != matiere or not serie_va(b["series"], serie): continue
        g = genre(b.get("l") or [], b.get("p", FIN))
        if g and garder(b["id"], b.get("l") or []): C.append((g, b["id"], b["d"], b["lecon"], b["q"], b["r"]))
    for n, mt, s, d, lec, f in exercices_calcul.CALCUL:
        if n != niveau or mt != matiere or not serie_va(s, serie): continue
        l, p = CALCUL.get(f.__name__, [[], FIN])
        g = "revision" if not p else (genre(l, p) if l else None)
        if g and garder("g:" + lec, l): C.append((g, "g:" + lec, d, lec, f, None))
    return e, m, C
def _faire(x, graine):
    g, ref, d, lec, q, r = x
    if r is None: q, r = q(random.Random("%s|%s" % (graine, ref)))
    return {"ref": ref, "genre": g, "lecon": lec, "d": d, "q": q, "r": r}
def _trier(C, vus, graine):
    """Jamais deux fois le même énoncé ; pour le calcul (nombres nouveaux à chaque fois), on change de leçon si possible."""
    r = random.Random(graine); C = [x for x in C if x[5] is None or x[1] not in vus]; r.shuffle(C)
    rec = set(list(vus)[-6:]); C.sort(key=lambda x: (x[1] in rec, x[2])); return C
def guide_de(e, m):
    if not m: return {"lecon": "", "partie": ""}
    return {"lecon": m["titre"], "partie": m["nom"] if m["partie"] != FIN else "", "fini": m["partie"] == FIN}
def fabriquer(uid, niveau, matiere, serie, fil, banque, vus, graine, reviser=False):
    """3 exercices si possible : 1 sur la partie du jour, 1 sur la leçon en cours, 1 de révision. Sinon, travail guidé sur la partie du jour."""
    e, m, C = candidats(uid, niveau, matiere, serie, fil, banque); C = _trier(C, vus, graine); choix = []
    if reviser:                  # mode composition : 3 leçons différentes déjà faites, les plus anciennes comprises
        for x in sorted(C, key=lambda x: x[0] != "revision"):
            if len(choix) < 3 and x[3] not in [y[3] for y in choix]: choix.append(x)
    for g in () if reviser else ("jour", "lecon", "revision"):
        x = next((x for x in C if x[0] == g and x[1] not in [y[1] for y in choix]), None)
        if x: choix.append(x)
    for x in C:                  # complète, d'abord avec la leçon en cours
        if len(choix) >= 3: break
        if x[0] != "revision" and x not in choix: choix.append(x)
    for x in C:
        if len(choix) >= 3: break
        if x not in choix and x[3] not in [y[3] for y in choix]: choix.append(x)
    choix.sort(key=lambda x: (("jour", "lecon", "revision").index(x[0]), x[2]))
    guide = guide_de(e, m) if len(choix) < 3 or not reviser and not any(x[0] != "revision" for x in choix) else None
    if guide and reviser: guide = dict(guide, rev=1)
    return {"exos": [_faire(x, graine) for x in choix], "guide": guide, "fil": fil, "marque": {"titre": m["titre"], "partie": m["nom"]} if m else None}
def pas_vu(uid, niveau, matiere, serie, banque, vus, d, i, graine):
    """« On n'a pas encore vu ça » : retire l'exercice, le garde pour plus tard et en met un autre à la place."""
    ex = d["exos"][i]; e, m, C = candidats(uid, niveau, matiere, serie, d.get("fil", ""), banque)
    sql("insert or replace into edt_pasvu(uid,ref,toujours) values(?,?,?)", (uid, ex["ref"], 1 if ex.get("genre", "revision") == "revision" or (m and m["partie"] == FIN) else 0))
    pris = {x["ref"] for x in d["exos"]}; C = [x for x in _trier(C, vus, graine) if x[1] not in pris]
    C.sort(key=lambda x: x[0] != ex.get("genre"))
    if C: d["exos"][i] = _faire(C[0], graine)
    else:
        d["exos"].pop(i); d["guide"] = d.get("guide") or guide_de(e, m)
    return d
def resume(uid, niveau, serie):
    """Pour l'onglet « Mes leçons » et pour le parent."""
    R = []
    for (mat,) in sql("select distinct matiere from edt_marque where uid=? order by matiere", (uid,)).fetchall():
        e = etat(uid, niveau, mat, serie)
        for f in e["fils"]:
            if f in e["marques"]:
                m = e["marques"][f]; T = [x for x in e["L"] if x["f"] == f]
                R.append({"matiere": mat, "fil": f, "titre": m["titre"], "nom": m["nom"], "faites": sum(x["id"] in e["faites"] for x in T), "total": len(T)})
    return R
