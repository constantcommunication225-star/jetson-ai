"""Nettoyage du corpus : (1) caractères de la police Symbol/Wingdings (U+F0xx) remplacés par les vrais signes (∞, ≥, →, α, puces…) ;
(2) mots répétés de suite (« Leçon Leçon 1 ») dans les cours de Mathématiques ; (3) +∞ / −∞ mal lus par l'OCR des sujets du BAC.
Relançable sans danger. Usage : python tools/nettoyer_maths.py   (ne touche à aucun autre contenu)"""
import json, re, sys
from pathlib import Path
ICI = Path(__file__).resolve().parent.parent
S = {0x20: " ", 0x22: "∀", 0x2a: "*", 0x3c: "<", 0x3e: ">", 0x5b: "[", 0x5d: "]", 0x44: "Δ", 0x46: "Φ", 0x47: "Γ", 0x4c: "Λ", 0x50: "Π", 0x51: "Θ", 0x53: "Σ", 0x57: "Ω",
     0x61: "α", 0x62: "β", 0x63: "χ", 0x64: "δ", 0x65: "ε", 0x66: "φ", 0x67: "γ", 0x68: "η", 0x69: "ι", 0x6a: "φ", 0x6b: "κ", 0x6c: "λ", 0x6d: "μ", 0x6e: "ν", 0x6f: "ο", 0x70: "π", 0x71: "θ",
     0x72: "ρ", 0x73: "σ", 0x74: "τ", 0x75: "υ", 0x77: "ω", 0x78: "ξ", 0x79: "ψ", 0x7a: "ζ",
     0xa3: "≤", 0xa5: "∞", 0xa7: "•", 0xa8: "•", 0xae: "→", 0xac: "←", 0xb1: "±", 0xb3: "≥", 0xb4: "×", 0xb7: "•", 0xb8: "÷", 0xb9: "≠", 0xba: "≡", 0xbb: "≈", 0xc7: "∩", 0xc8: "∪", 0xcc: "⊄",
     0xce: "∈", 0xcf: "∉", 0xd0: "∠", 0xd6: "√", 0xd7: "⋅", 0xd8: "•", 0xde: "⇒", 0xdb: "⇔", 0xdc: "⇐", 0xe5: "Σ", 0xf2: "∫", 0xfc: "✓", 0xfb: "✗",
     0xe6: "(", 0xf6: ")", 0xe9: "[", 0xf9: "]", 0xec: "{", 0xfc + 0x100: ""}
def symboles(t):
    def r(m):
        return S.get(ord(m.group(0)) - 0xF000, "")
    return re.sub(r"[-]", r, t)

MOT = re.compile(r"\b([A-Za-zÀ-ÿ]{3,})([ \t]*\n?[ \t]*)\1\b")
OK = {"nous", "vous", "bien", "tout", "très", "plus", "moins", "pour", "dans", "sans"}  # répétitions possibles en français
def mots(t):
    def r(m):
        return m.group(0) if m.group(1).lower() in OK else m.group(1)
    for _ in range(2): t = MOT.sub(r, t)
    # lignes identiques de suite
    L = t.split("\n"); out = []
    for l in L:
        if out and l == out[-1] and len(l) > 8: continue
        out.append(l)
    return "\n".join(out)

INF = re.compile(r"(?<![\w)])([+\-−—–])\s?(?:co|oo|c0|œ)(?![\wé])")
def ocr_inf(t):
    return INF.sub(lambda m: ("+∞" if m.group(1) == "+" else "−∞"), t)

def lim(t):
    t = re.sub(r"\blim(?=[a-zA-Z]\()", "lim ", t)  # « limf(x) » -> « lim f(x) »
    t = re.sub(r"→\s*>\s*([\w−+.,]+)", r"→\1⁺", t); t = re.sub(r"→\s*<\s*([\w−+.,]+)", r"→\1⁻", t)  # x→> a : x tend vers a par valeurs supérieures
    t = re.sub(r"\blimites? lim\b", lambda m: m.group(0).split()[0], t)
    return t

def nettoyer(d):
    t = symboles(d["texte"])
    if d["matiere"] == "Mathématiques":
        t = mots(t); t = lim(t)
        if d["source"].startswith(("BAC/", "BEPC/")): t = ocr_inf(t)
    return t

if __name__ == "__main__":
    p = ICI / "corpus.jsonl"; docs = [json.loads(l) for l in open(p, encoding="utf8")]; n = 0
    for d in docs:
        t = nettoyer(d)
        if t != d["texte"]: d["texte"] = t; n += 1
    with open(p, "w", encoding="utf8") as f:
        for d in docs: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print("%d extraits nettoyés sur %d." % (n, len(docs)))
