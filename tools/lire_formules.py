"""Lecture de PDF de cours avec formules : exposants (^), indices (_), fractions ((a)/(b)), lettres mathématiques normalisées.
Utilisé par ajouter_5e.py pour Mathématiques et Physique-Chimie. Nécessite pdfplumber."""
import re, unicodedata, statistics
import pdfplumber
try:
    from nettoyer_maths import S as _SYM
except Exception:
    import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from nettoyer_maths import S as _SYM

def _norm(s):
    s = re.sub(r"[\uf000-\uf0ff]", lambda m: _SYM.get(ord(m.group(0)) - 0xF000, ""), s)
    return unicodedata.normalize("NFKC", s)

def _rendre(cs):
    gros = [c for c in cs if c["text"].strip() and not c["text"].startswith("\x01")]
    if not gros: return ""
    tailles = sorted(c["size"] for c in gros); mode = tailles[len(tailles) // 2]
    base = statistics.median([(c["top"] + c["bottom"]) / 2 for c in gros if c["size"] >= mode * 0.9] or [(c["top"] + c["bottom"]) / 2 for c in gros])
    s, prev, mode_ex, buf = "", None, "", ""
    def vider():
        nonlocal s, mode_ex, buf
        if buf:
            s += ("^" if mode_ex == "^" else "_") + (buf if len(buf) == 1 else "(" + buf + ")")
        mode_ex, buf = "", ""
    for c in cs:
        t = c["text"]
        if not t.strip() and not t.startswith("\x01"):
            vider(); s += " " if not s.endswith(" ") else ""; prev = c; continue
        mid = (c["top"] + c["bottom"]) / 2
        kind = ""
        if not t.startswith("\x01") and c["size"] <= mode * 0.82:
            if mid < base - mode * 0.12: kind = "^"
            elif mid > base + mode * 0.25: kind = "_"
        if kind and prev is not None and kind == mode_ex and c["x0"] - prev["x1"] < mode * 0.6: buf += _norm(t)
        else:
            vider()
            if prev is not None and not kind and c["x0"] - prev["x1"] > mode * 0.28 and not s.endswith(" "): s += " "
            if kind: mode_ex, buf = kind, _norm(t)
            else: s += _norm(t)
        prev = c
    vider()
    s = s.replace("\x01", "").replace("\x02", "")
    return re.sub(r"[ \t]+", " ", s).strip()

def _texte_zone(chars, ix):
    """Numérateur ou dénominateur : peut contenir des exposants ; renvoie une ligne."""
    L = sorted((chars[i] for i in ix), key=lambda c: c["x0"])
    return _rendre(L)

def _fractions(page, chars):
    """Remplace numérateur / barre / dénominateur par un caractère synthétique '(a)/(b)'."""
    barres = []
    for r in list(page.rects) + list(page.lines):
        w = r["x1"] - r["x0"]; h = abs(r["bottom"] - r["top"])
        if 4 < w < 300 and h < 1.6: barres.append(r)
    if not barres: return chars
    used = set(); synth = []
    for b in barres:
        cx0, cx1 = b["x0"] - 1.5, b["x1"] + 1.5; yb = (b["top"] + b["bottom"]) / 2
        haut = [i for i, c in enumerate(chars) if i not in used and cx0 <= (c["x0"] + c["x1"]) / 2 <= cx1 and yb - 14 <= c["bottom"] <= yb + 1.5 and c["top"] < yb and c["text"].strip()]
        bas = [i for i, c in enumerate(chars) if i not in used and cx0 <= (c["x0"] + c["x1"]) / 2 <= cx1 and yb - 1.5 <= c["top"] <= yb + 5 and c["bottom"] > yb and c["text"].strip()]
        if not haut or not bas: continue
        # numérateur : sa base doit toucher la barre ; ligne unique de chaque côté ; largeur cohérente avec la barre
        hb = max(chars[i]["bottom"] for i in haut); ht = min(chars[i]["top"] for i in haut)
        bt = min(chars[i]["top"] for i in bas); bb = max(chars[i]["bottom"] for i in bas)
        if yb - hb > 5 or bt - yb > 5 or hb - ht > 18 or bb - bt > 18: continue
        wn = max(chars[i]["x1"] for i in haut) - min(chars[i]["x0"] for i in haut); wd = max(chars[i]["x1"] for i in bas) - min(chars[i]["x0"] for i in bas)
        if (b["x1"] - b["x0"]) > max(wn, wd) + 8 or len(haut) > 14 or len(bas) > 14 or (b["x1"] - b["x0"]) > 110: continue
        sn = statistics.median(chars[i]["size"] for i in haut); sd = statistics.median(chars[i]["size"] for i in bas)
        if abs(sn - sd) > 0.25 * max(sn, sd): continue
        num, den = _texte_zone(chars, haut), _texte_zone(chars, bas)
        if re.search(r"[A-Za-zÀ-ÿ]{6,}", num + den): continue
        if not num or not den: continue
        used.update(haut); used.update(bas)
        sz = statistics.median(chars[i]["size"] for i in haut + bas)
        synth.append({"text": "\x01(%s)/(%s)\x02" % (num, den) if (len(num) > 1 or len(den) > 1) else "\x01%s/%s\x02" % (num, den), "x0": b["x0"], "x1": b["x1"], "top": yb - sz * 0.6, "bottom": yb + sz * 0.4, "size": sz})
    return [c for i, c in enumerate(chars) if i not in used] + synth

def _limites(chars):
    """« lim » avec le texte placé dessous (x→a) : devient la forme « lim_(x→a) » au lieu de lettres mélangées."""
    ordre = sorted(range(len(chars)), key=lambda i: (round(chars[i]["top"]), chars[i]["x0"]))
    pris = set(); synth = []
    for n in range(len(ordre) - 2):
        a, b, c = (chars[ordre[n + k]] for k in range(3))
        if (a["text"], b["text"], c["text"]) != ("l", "i", "m") or ordre[n] in pris: continue
        if abs(a["top"] - b["top"]) > 1.5 or abs(b["top"] - c["top"]) > 1.5 or b["x0"] - a["x1"] > 1.5 or c["x0"] - b["x1"] > 1.5: continue
        # pas « limite », « limiter », « élimine » : la lettre juste avant ou après ne doit pas être une lettre collée
        voisins = [d for j, d in enumerate(chars) if j not in (ordre[n], ordre[n + 1], ordre[n + 2]) and abs(d["top"] - a["top"]) < 2 and d["text"].isalpha() and (-1.5 < d["x0"] - c["x1"] < 1.5 or -1.5 < a["x0"] - d["x1"] < 1.5)]
        if voisins: continue
        x0, x1 = a["x0"], c["x1"]; bas = a["bottom"]
        sous = [j for j, d in enumerate(chars) if j not in pris and d["text"].strip() and d["size"] < a["size"] * 1.02 and x0 - 8 <= (d["x0"] + d["x1"]) / 2 <= x1 + 8 and bas - 4 <= d["top"] + (d["bottom"] - d["top"]) * 0.3 <= bas + 14 and d["top"] > a["top"] + 2 and j not in ordre[n:n + 3]]
        sous = [j for j in sous if chars[j]["bottom"] > bas - 1]
        if not sous: continue
        txt = _rendre(sorted((chars[j] for j in sous), key=lambda d: d["x0"]))
        if not txt or len(txt) > 30: continue
        pris.update(sous); pris.update(ordre[n:n + 3])
        synth.append({"text": "\x01lim_(%s) \x02" % txt, "x0": x0, "x1": c["x1"] + 1, "top": a["top"], "bottom": a["bottom"], "size": a["size"]})
    return [d for j, d in enumerate(chars) if j not in pris] + synth

def lire_page(page):
    chars = [c for c in page.chars if c["text"] != "\x00"]
    if not chars: return ""
    chars = _limites(chars)
    chars = _fractions(page, chars)
    chars.sort(key=lambda c: ((c["top"] + c["bottom"]) / 2, c["x0"]))
    lignes = []
    for c in chars:
        hc = c["bottom"] - c["top"]; mid = (c["top"] + c["bottom"]) / 2
        place = None
        for L in reversed(lignes[-4:]):
            ov = min(L["b"], c["bottom"]) - max(L["t"], c["top"])
            if ov > 0.45 * min(L["b"] - L["t"], hc):
                place = L; break
        if place is None:
            place = {"t": c["top"], "b": c["bottom"], "c": []}; lignes.append(place)
        place["c"].append(c); place["t"] = min(place["t"], c["top"]); place["b"] = max(place["b"], c["bottom"])
    out = []
    for L in lignes:
        s = _rendre(sorted(L["c"], key=lambda c: c["x0"]))
        if s: out.append(s)
    return "\n".join(out)

def lire_pdf(path):
    pages = []
    with pdfplumber.open(str(path)) as pdf:
        for p in pdf.pages:
            try: pages.append(lire_page(p))
            except Exception: pages.append(p.extract_text() or "")
    t = "\n".join(pages)
    return re.sub(r"(\d)\^\(?(è?me|ème|e|re|nde|er|ère)\)?", r"\1\2", t)  # 5^(ème) -> 5ème

if __name__ == "__main__":
    import sys
    print(lire_pdf(sys.argv[1]))
