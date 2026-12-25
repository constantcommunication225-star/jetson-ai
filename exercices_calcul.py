# -*- coding: utf-8 -*-
"""Jetson AI – ajout A1 : exercices de calcul fabriqués automatiquement (Mathématiques et Physique-Chimie).
Les nombres changent à chaque fois et le corrigé est CALCULÉ par le programme : aucun appel à l'IA, donc aucun crédit.
Chaque fonction reçoit un tirage au hasard r et renvoie (énoncé, corrigé)."""
from fractions import Fraction as F
from math import gcd

def n(x):
    """Nombre écrit à la française : 1 250,5"""
    x = round(float(x), 6)
    s = "{:,.6f}".format(abs(x)).rstrip("0").rstrip(".").replace(",", " ").replace(".", ",")
    return ("−" if x < 0 else "") + s
def fr(f):
    f = F(f)
    if f.denominator == 1: return str(f.numerator)
    return ("-" if f < 0 else "") + "\\frac{%d}{%d}" % (abs(f.numerator), f.denominator)
def simp(a, b):
    """fraction a/b, suivie de sa forme simplifiée seulement si elle est différente"""
    return "\\frac{%d}{%d}" % (a, b) + ("" if gcd(a, b) == 1 and b != 1 else " = " + fr(F(a, b)))
def sg(x): return ("+ %d" % x) if x >= 0 else ("- %d" % -x)
def par(x): return "(%d)" % x if x < 0 else "%d" % x
def poly(*c):
    """poly(a,b,c) -> a x^2 + b x + c, en LaTeX"""
    s, d = "", len(c) - 1
    for i, k in enumerate(c):
        p = d - i
        if k == 0: continue
        v = "" if p == 0 else ("x" if p == 1 else "x^%d" % p)
        a = abs(k); m = v if (a == 1 and p) else "%d%s" % (a, v)
        s += (("-" if k < 0 else "") if not s else (" - " if k < 0 else " + ")) + m
    return s or "0"
def nz(r, a, b):
    while True:
        x = r.randint(a, b)
        if x: return x
PRC = ["Koffi", "Yao", "Fatou", "Konan", "Moussa", "Kouassi", "Marie", "Salif"]
PRE = ["Awa", "Koffi", "Aya", "Yao", "Fatou", "Konan", "Adjoua", "Moussa", "Akissi", "Kouassi"]

# ---------------- 6e ----------------
def m6_frac(r):
    d = r.choice([5, 7, 9, 11, 13]); a, b, c = r.randint(1, 9), r.randint(1, 9), r.randint(1, 9)
    return ("Calcule :\n1. $\\frac{%d}{%d} + \\frac{%d}{%d}$\n2. $\\frac{%d}{%d} + \\frac{%d}{%d} + \\frac{%d}{%d}$" % (a, d, b, d, a, d, b, d, c, d),
            "Les fractions ont le même dénominateur : on additionne les numérateurs.\n1. $\\frac{%d + %d}{%d} = \\frac{%d}{%d}$\n2. $\\frac{%d + %d + %d}{%d} = \\frac{%d}{%d}$" % (a, b, d, a + b, d, a, b, c, d, a + b + c, d))
def m6_rect(r):
    L, l = r.randint(12, 40), r.randint(5, 11); p = r.choice([1500, 2000, 2500])
    return ("Un jardin rectangulaire a %d m de longueur et %d m de largeur.\n1. Calcule son périmètre.\n2. On l’entoure d’un grillage qui coûte %s F le mètre. Calcule la dépense." % (L, l, n(p)),
            "1. P = 2 × (L + l) = 2 × (%d + %d) = %d m.\n2. Dépense : %d × %s = %s F." % (L, l, 2 * (L + l), 2 * (L + l), n(p), n(2 * (L + l) * p)))
def m6_prop(r):
    k, a, b = r.choice([150, 200, 250, 300, 350]), r.randint(3, 6), r.randint(7, 12); q = r.choice(PRE)
    return ("%s achète %d cahiers identiques et paie %s F.\n1. Calcule le prix d’un cahier.\n2. Calcule le prix de %d cahiers.\n3. Avec %s F, combien de cahiers peut-on acheter ?" % (q, a, n(k * a), b, n(k * 15)),
            "1. %s ÷ %d = %s F.\n2. %d × %s = %s F.\n3. %s ÷ %s = 15 cahiers." % (n(k * a), a, n(k), b, n(k), n(k * b), n(k * 15), n(k)))
def m6_marche(r):
    t, p, o = r.randint(2, 4), r.choice([400, 500, 600]), r.choice([750, 900, 1250]); tot = t * p + o; b = 5000
    return ("La mère de %s va au marché avec un billet de 5 000 F. Elle achète %d kg de tomates à %d F le kg et de l’huile à %s F.\n1. Calcule la dépense totale.\n2. Calcule la monnaie qu’on lui rend.\n3. Peut-elle encore acheter un poulet à 3 000 F ? Justifie." % (r.choice(PRC), t, p, n(o)),
            "1. %d × %d + %s = %s F.\n2. 5 000 − %s = %s F.\n3. %s, car %s F est %s 3 000 F." % (t, p, n(o), n(tot), n(tot), n(b - tot), "Oui" if b - tot >= 3000 else "Non", n(b - tot), ("égal à" if b - tot == 3000 else "supérieur à") if b - tot >= 3000 else "inférieur à"))
def m6_dec(r):
    a, b, c = r.randint(101, 989) / 10, r.randint(1001, 4999) / 100, r.randint(11, 99) / 10
    return ("Pose et effectue :\n1. %s + %s\n2. %s − %s\n3. %s × 6" % (n(a), n(b), n(a + b), n(c), n(c)), "1. %s\n2. %s\n3. %s" % (n(a + b), n(a + b - c), n(c * 6)))
# ---------------- 5e ----------------
def m5_rel(r):
    a, b, c, d = r.randint(3, 15), r.randint(3, 15), r.randint(3, 15), r.randint(3, 15)
    return ("Calcule :\n1. $(-%d) + (+%d)$\n2. $(-%d) + (-%d)$\n3. $(+%d) - (-%d)$" % (a, b, c, d, a, d), "1. $%d$\n2. $%d$\n3. $%d + %d = %d$ (soustraire un nombre, c’est ajouter son opposé)" % (b - a, -c - d, a, d, a + d))
def m5_tri(r):
    a, b = r.randint(35, 70), r.randint(40, 65)
    return ("Un triangle ABC a un angle de sommet A qui mesure %d° et un angle de sommet B qui mesure %d°.\n1. Calcule la mesure de l’angle de sommet C.\n2. Ce triangle est-il rectangle ?" % (a, b),
            "1. La somme des angles d’un triangle est 180°. C = 180 − (%d + %d) = %d°.\n2. %s" % (a, b, 180 - a - b, "Oui, car l’angle de sommet C mesure 90°." if a + b == 90 else "Non, car aucun angle ne mesure 90°."))
def m5_frac(r):
    b = r.choice([3, 4, 5, 7]); k = r.choice([2, 3]); a, c = r.randint(1, b - 1), r.randint(1, b * k - 1)
    s = F(a, b) + F(c, b * k); num = a * k + c
    return ("Calcule et donne le résultat sous forme de fraction irréductible : $\\frac{%d}{%d} + \\frac{%d}{%d}$" % (a, b, c, b * k),
            "On réduit au même dénominateur %d : $\\frac{%d}{%d} + \\frac{%d}{%d} = \\frac{%d}{%d}$%s" % (b * k, a * k, b * k, c, b * k, num, b * k, "" if s == F(num, b * k) and gcd(num, b * k) == 1 else " $= %s$" % fr(s)))
def m5_pdec(r):
    ps = r.sample([2, 3, 5, 7, 11], 3)
    return _pdec(r, ps[0] ** 2 * ps[1] * ps[2], sorted([ps[0]] * 2 + ps[1:]))
def _pdec(r, x, L):
    y, a, b = r.choice([(51, 3, 17), (57, 3, 19), (87, 3, 29), (91, 7, 13)])
    return ("1. Décompose %s en produit de facteurs premiers.\n2. Le nombre %d est-il premier ? Justifie." % (n(x), y), "1. %s = %s.\n2. Non, car %d = %d × %d : il a d’autres diviseurs que 1 et lui-même." % (n(x), " × ".join(map(str, L)), y, a, b))
def m5_pct(r):
    e, p = r.choice([40, 50, 60, 80]), r.choice([20, 25, 30, 40, 45]); 
    while e * p % 100: p = r.choice([20, 25, 30, 40, 50])
    f = e * p // 100
    return ("Dans une classe de %d élèves, %d %% sont des filles.\n1. Calcule le nombre de filles.\n2. Calcule le nombre de garçons.\n3. Dans une autre classe, 12 élèves sur 48 viennent à vélo. Quel pourcentage cela représente-t-il ?" % (e, p),
            "1. %d × %d ÷ 100 = %d filles.\n2. %d − %d = %d garçons.\n3. 12 ÷ 48 × 100 = 25 %%." % (e, p, f, e, f, e - f))
# ---------------- 4e ----------------
def m4_prod(r):
    a, b, c = r.randint(2, 9), r.randint(2, 9), r.randint(2, 5)
    return ("Calcule :\n1. $(-%d) \\times (-%d)$\n2. $(-%d) \\times (+%d)$\n3. $(-%d) \\times (-%d) \\times (-%d)$" % (a, b, a, c, a, b, c), "1. $%d$ (deux facteurs négatifs : produit positif)\n2. $%d$\n3. $%d$ (trois facteurs négatifs : produit négatif)" % (a * b, -a * c, -a * b * c))
def m4_dev(r):
    a, b, c, d = r.randint(2, 6), nz(r, -7, 7), r.randint(2, 6), nz(r, -7, 7)
    return ("Développe puis réduis :\n$A = %d(x %s) + %d(x %s)$" % (a, sg(b), c, sg(d)), "$A = %dx %s + %dx %s$\n$A = %s$" % (a, sg(a * b), c, sg(c * d), poly(a + c, a * b + c * d)))
def m4_eq(r):
    x, a, c = nz(r, -6, 9), r.randint(5, 9), r.randint(2, 4); b = nz(r, -9, 9); d = a * x + b - c * x
    return ("Résous l’équation : $%s = %s$" % (poly(a, b), poly(c, d)), "$%dx - %dx = %d %s$\n$%dx = %d$\n$x = %d$\nVérification : les deux membres valent %d." % (a, c, d, sg(-b), a - c, d - b, x, a * x + b))
def m4_ratio(r):
    a, b, c, d = r.randint(1, 7), r.choice([3, 4, 5, 8]), r.randint(1, 7), r.choice([3, 6, 7, 9])
    return ("Calcule et simplifie :\n1. $\\frac{%d}{%d} \\times \\frac{%d}{%d}$\n2. $\\frac{%d}{%d} \\div \\frac{%d}{%d}$" % (a, b, c, d, a, b, c, d),
            "1. $\\frac{%d \\times %d}{%d \\times %d} = %s$\n2. Diviser, c’est multiplier par l’inverse : $\\frac{%d}{%d} \\times \\frac{%d}{%d} = %s$" % (a, c, b, d, simp(a * c, b * d), a, b, d, c, simp(a * d, b * c)))
def m4_pb(r):
    x, k = r.randint(8, 20), r.randint(3, 9) * 100; p = r.choice(PRC); x *= 100; s = 3 * x + k
    return ("%s et sa sœur se partagent %s F. La sœur reçoit le double de la part de %s, plus %s F.\n1. On note x la part de %s. Écris une équation.\n2. Résous-la et donne les deux parts." % (p, n(s), p, n(k), p),
            "1. x + (2x + %d) = %d\n2. 3x = %d, donc x = %d.\nPart de %s : %s F. Part de sa sœur : 2 × %s + %s = %s F." % (k, s, s - k, x, p, n(x), n(x), n(k), n(2 * x + k)))
# ---------------- 3e ----------------
TP = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (9, 12, 15), (8, 15, 17), (12, 16, 20)]
def m3_pyth(r):
    a, b, c = r.choice(TP)
    return ("ABC est un triangle rectangle en A tel que AB = %d cm et AC = %d cm.\n1. Calcule BC.\n2. Calcule cos de l’angle de sommet B (sous forme de fraction simplifiée)." % (a, b),
            "1. D’après la propriété de Pythagore : BC² = AB² + AC² = %d + %d = %d, donc BC = %d cm.\n2. $\\cos B = \\frac{AB}{BC} = \\frac{%d}{%d}%s$" % (a * a, b * b, c * c, c, a, c, "" if gcd(a, c) == 1 else " = " + fr(F(a, c))))
def m3_rac(r):
    p = r.choice([2, 3, 5]); a, b, c = r.randint(2, 5), r.randint(3, 6), r.randint(2, 4); s = a + b - c
    return ("Écris sous la forme $a\\sqrt{%d}$ : $A = \\sqrt{%d} + \\sqrt{%d} - \\sqrt{%d}$" % (p, a * a * p, b * b * p, c * c * p),
            "$\\sqrt{%d} = %d\\sqrt{%d}$ ; $\\sqrt{%d} = %d\\sqrt{%d}$ ; $\\sqrt{%d} = %d\\sqrt{%d}$\n$A = (%d + %d - %d)\\sqrt{%d} = %d\\sqrt{%d}$" % (a * a * p, a, p, b * b * p, b, p, c * c * p, c, p, a, b, c, p, s, p))
def m3_id(r):
    a, b = r.choice([(2, 1), (2, 3), (2, 5), (3, 1), (3, 2), (3, 4), (4, 3), (5, 2), (5, 3)])
    return ("On donne $E = (%dx + %d)(%dx - %d)$ et $G = (%dx + %d)^2$.\n1. Développe E.\n2. Développe et réduis G.\n3. Résous l’équation $E = 0$." % (a, b, a, b, a, b),
            "1. $E = %dx^2 - %d$\n2. $G = %s$\n3. Un produit est nul si l’un de ses facteurs est nul : $x = %s$ ou $x = %s$." % (a * a, b * b, poly(a * a, 2 * a * b, b * b), fr(F(-b, a)), fr(F(b, a))))
def m3_sys(r):
    s, c = r.choice([(500, 300), (700, 400), (600, 250), (800, 350)]); a, b = r.randint(2, 4), r.randint(5, 7); u, v = r.randint(5, 7), r.randint(2, 4)
    t1, t2 = a * s + b * c, u * s + v * c; det = a * v - b * u
    return ("%s paie %s F pour %d stylos et %d cahiers. %s paie %s F pour %d stylos et %d cahiers, aux mêmes prix.\nCalcule le prix d’un stylo et le prix d’un cahier." % (PRE[0], n(t1), a, b, PRE[1], n(t2), u, v),
            "On note x le prix d’un stylo et y le prix d’un cahier.\n%dx + %dy = %d\n%dx + %dy = %d\nOn multiplie la 1re équation par %d et la 2e par %d, puis on soustrait :\n(%d − %d) y = %d − %d, soit %dy = %d, donc y = %d.\nOn remplace : %dx = %d − %d = %d, donc x = %d.\nUn stylo coûte %d F et un cahier coûte %d F." % (a, b, t1, u, v, t2, u, a, b * u, v * a, t1 * u, t2 * a, -det, t1 * u - t2 * a, c, a, t1, b * c, a * s, s, s, c))
def m3_thal(r):
    k = r.choice([2, 3, 4]); am, an, mn = r.randint(2, 5), r.randint(3, 6), r.randint(3, 5)
    return ("Dans un triangle ABC, M est un point du segment [AB] et N un point du segment [AC]. Les droites (MN) et (BC) sont parallèles.\nOn donne AM = %d cm, AB = %d cm, AN = %d cm et MN = %d cm.\nCalcule AC et BC." % (am, am * k, an, mn),
            "D’après la propriété de Thalès : $\\frac{AM}{AB} = \\frac{AN}{AC} = \\frac{MN}{BC} = \\frac{%d}{%d} = \\frac{1}{%d}$\nAC = %d × %d = %d cm et BC = %d × %d = %d cm." % (am, am * k, k, k, an, k * an, k, mn, k * mn))
# ---------------- 2nde ----------------
def m2_int(r):
    a, b = nz(r, -8, 8), r.randint(2, 9)
    return ("1. Écris sous forme d’intervalle l’ensemble des réels x tels que $|x %s| \\leq %d$.\n2. Écris sous forme d’intervalle l’ensemble des réels x tels que $x > %d$." % (sg(-a), b, a), "1. $%d \\leq x %s \\leq %d$, donc $%d \\leq x \\leq %d$ : c’est l’intervalle $[%d ; %d]$.\n2. $]%d ; +\\infty[$" % (-b, sg(-a), b, a - b, a + b, a - b, a + b, a))
def m2_trin(r):
    p, q = nz(r, -6, 6), nz(r, -6, 6)
    while p == q: q = nz(r, -6, 6)
    p, q = sorted((p, q)); b, c = -(p + q), p * q
    return ("On donne le polynôme $P(x) = %s$.\n1. Calcule $P(%d)$.\n2. Factorise $P(x)$.\n3. Résous l’inéquation $P(x) \\leq 0$." % (poly(1, b, c), p), "1. $P(%d) = 0$, donc %d est une racine.\n2. Le produit des racines est %d, donc l’autre racine est %d : $P(x) = (x %s)(x %s)$.\n3. $P(x)$ est négatif ou nul entre les racines : $S = [%d ; %d]$." % (p, p, c, q, sg(-p), sg(-q), p, q))
def m2_vec(r):
    A, B, k = (nz(r, -5, 5), nz(r, -5, 5)), (nz(r, -5, 5), nz(r, -5, 5)), r.choice([2, 3])
    u = (B[0] - A[0], B[1] - A[1])
    if u == (0, 0): B = (A[0] + 2, A[1] + 1); u = (2, 1)
    C = (A[0] + k * u[0], A[1] + k * u[1])
    return ("Dans un repère, on donne A(%d ; %d), B(%d ; %d) et C(%d ; %d).\n1. Calcule les coordonnées des vecteurs $\\vec{AB}$ et $\\vec{AC}$.\n2. Les points A, B et C sont-ils alignés ? Justifie." % (A + B + C),
            "1. $\\vec{AB}(%d ; %d)$ et $\\vec{AC}(%d ; %d)$.\n2. $\\vec{AC} = %d\\vec{AB}$ : les vecteurs sont colinéaires, donc A, B et C sont alignés." % (u + (k * u[0], k * u[1], k)))
def m2_scal(r):
    a, b, c, d = nz(r, -6, 6), nz(r, -6, 6), nz(r, -6, 6), nz(r, -6, 6); s = a * c + b * d
    if r.random() < .4: c, d = -b, a; s = 0
    return ("Dans un repère orthonormé, on donne $\\vec{u}(%d ; %d)$ et $\\vec{v}(%d ; %d)$.\n1. Calcule le produit scalaire $\\vec{u} \\cdot \\vec{v}$.\n2. Les vecteurs sont-ils orthogonaux ?" % (a, b, c, d), "1. $%s \\times %s + %s \\times %s = %d$\n2. %s" % (par(a), par(c), par(b), par(d), s, "Oui, car le produit scalaire est nul." if s == 0 else "Non, car le produit scalaire n’est pas nul."))
# ---------------- 1ère ----------------
def m1_eq2(r):
    a = r.choice([1, 2]); p, q = nz(r, -5, 6), nz(r, -5, 6)
    while p == q: q = nz(r, -5, 6)
    p, q = sorted((p, q)); b, c = -a * (p + q), a * p * q; D = b * b - 4 * a * c; k = a * (q - p)
    return ("Résous dans $\\mathbb{R}$ : $%s = 0$" % poly(a, b, c), "$\\Delta = b^2 - 4ac = %d$, donc $\\sqrt{\\Delta} = %d$.\n$x_1 = \\frac{%d - %d}{%d} = %d$ et $x_2 = \\frac{%d + %d}{%d} = %d$\n$S = \\{%d ; %d\\}$" % (D, k, -b, k, 2 * a, p, -b, k, 2 * a, q, p, q))
def m1_deriv(r):
    p, q, d = r.randint(-3, -1), r.randint(1, 3), r.randint(-4, 5); b, c = -3 * (p + q), 6 * p * q
    f = lambda x: 2 * x ** 3 + b * x * x + c * x + d
    return ("Soit f la fonction définie sur $\\mathbb{R}$ par $f(x) = %s$.\n1. Calcule $f'(x)$.\n2. Étudie le signe de $f'(x)$.\n3. Donne le sens de variation de f et ses extremums." % poly(2, b, c, d),
            "1. $f'(x) = %s = 6(x %s)(x %s)$\n2. $f'(x)$ est positif à l’extérieur des racines %d et %d, et négatif entre elles.\n3. f est croissante sur $]-\\infty ; %d]$, décroissante sur $[%d ; %d]$, croissante sur $[%d ; +\\infty[$.\nMaximum relatif : $f(%d) = %d$. Minimum relatif : $f(%d) = %d$." % (poly(6, 2 * b, c), sg(-p), sg(-q), p, q, p, p, q, q, p, f(p), q, f(q)))
def m1_suite(r):
    u, k, N = r.randint(-4, 9), nz(r, -5, 7), r.choice([10, 15, 20]); un = u + N * k
    return ("$(u_n)$ est une suite arithmétique de premier terme $u_0 = %d$ et de raison %d.\n1. Exprime $u_n$ en fonction de n.\n2. Calcule $u_{%d}$.\n3. Calcule la somme $S = u_0 + u_1 + ... + u_{%d}$." % (u, k, N, N), "1. $u_n = %d %sn$\n2. $u_{%d} = %d$\n3. Il y a %d termes : $S = %d \\times \\frac{%d %s}{2} = %s$" % (u, ("+ " if k > 0 else "- ") + ("" if abs(k) == 1 else str(abs(k))), N, un, N + 1, N + 1, u, sg(un), n(F((N + 1) * (u + un), 2)).replace("−", "-").replace(" ", "")))
def m1_comb(r):
    g, f = r.randint(4, 6), r.randint(4, 6); c2 = lambda x: x * (x - 1) // 2
    T = g + f; tot = T * (T - 1) * (T - 2) // 6
    return ("Un club compte %d garçons et %d filles. On choisit au hasard et en même temps 3 élèves.\n1. Combien y a-t-il de choix possibles ?\n2. Combien de choix contiennent exactement 2 filles ?" % (g, f), "1. $C_{%d}^{3} = \\frac{%d \\times %d \\times %d}{3 \\times 2 \\times 1} = %d$\n2. On choisit 2 filles parmi %d et 1 garçon parmi %d : $C_{%d}^{2} \\times C_{%d}^{1} = %d \\times %d = %d$" % (T, T, T - 1, T - 2, tot, f, g, f, g, c2(f), g, c2(f) * g))
# ---------------- Terminale ----------------
def mt_lim(r):
    a, b, c, d = nz(r, -6, 6), nz(r, -5, 5), nz(r, -5, 5), nz(r, -5, 5)
    while a * d == b * c: d = nz(r, -9, 9)
    return ("Calcule la limite en $+\\infty$ de la fonction f définie par $f(x) = \\frac{%s}{%s}$ et interprète graphiquement." % (poly(a, b), poly(c, d)), "$\\lim_{x \\to +\\infty} f(x) = \\lim_{x \\to +\\infty} \\frac{%s}{%s} = %s$\nLa droite d’équation $y = %s$ est asymptote horizontale à la courbe de f en $+\\infty$." % (poly(a, 0), poly(c, 0), fr(F(a, c)), fr(F(a, c))))
def mt_ln(r):
    a, b, k, y = r.randint(2, 5), nz(r, -8, 8), r.randint(2, 4), r.choice([3, 5, 7]); e = poly(a, b)
    return ("Résous dans $\\mathbb{R}$ :\n1. $\\ln(%s) = 0$\n2. $e^{%dx} = %d$" % (e, k, y), "1. Il faut $%s > 0$. $\\ln(%s) = 0$ équivaut à $%s = 1$, donc $x = %s$ (valeur acceptée, car alors $%s = 1 > 0$).\n2. $%dx = \\ln %d$, donc $x = \\frac{\\ln %d}{%d}$." % (e, e, e, fr(F(1 - b, a)), e, k, y, y, k))
def mt_cplx(r):
    a, b = nz(r, -4, 4), r.randint(1, 5); B, C = -2 * a, a * a + b * b
    bi = "" if b == 1 else str(b)
    return ("Résous dans $\\mathbb{C}$ : $%s = 0$" % poly(1, B, C).replace("x", "z"), "$\\Delta = %d - %d = %d = (%di)^2$\n$z_1 = %d - %si$ et $z_2 = %d + %si$" % (B * B, 4 * C, -4 * b * b, 2 * b, a, bi, a, bi))
def mt_suite(r):
    q = r.choice([F(1, 2), F(1, 3), F(2, 3), F(1, 4)]); L = r.randint(2, 6); b = L * (1 - q); u = L + r.randint(1, 5)
    u1 = q * u + b
    return ("La suite $(u_n)$ est définie par $u_0 = %d$ et $u_{n+1} = %s u_n + %s$. On pose $v_n = u_n - %d$.\n1. Calcule $u_1$.\n2. Démontre que $(v_n)$ est géométrique.\n3. Exprime $u_n$ en fonction de n et donne sa limite." % (u, fr(q), fr(b), L),
            "1. $u_1 = %s$\n2. $v_{n+1} = u_{n+1} - %d = %s u_n + %s - %d = %s(u_n - %d) = %s v_n$. $(v_n)$ est géométrique de raison $%s$ et de premier terme $v_0 = %d$.\n3. $u_n = %d + %s(%s)^n$. Comme $-1 < %s < 1$, $\\lim u_n = %d$." % (fr(u1), L, fr(q), fr(b), L, fr(q), L, fr(q), fr(q), u - L, L, "" if u - L == 1 else "%d \\times " % (u - L), fr(q), fr(q), L))
def mt_int(r):
    a, b, m = r.randint(1, 4), nz(r, -5, 6), r.randint(1, 3); v = F(a * m ** 3) + F(b * m * m) 
    return ("Calcule l’intégrale $I = \\int_{0}^{%d} (%s) dx$" % (m, poly(3 * a, 2 * b, 0)), "Une primitive est $F(x) = %s$.\n$I = F(%d) - F(0) = %d$" % (poly(a, b, 0, 0), m, int(v)))
def mt_proba(r):
    m, p, q = r.choice([20, 30, 40, 60]), r.choice([80, 90, 95]), r.choice([85, 98, 99]); A, S, T = F(m, 100), F(p, 100), F(q, 100); t = A * S + (1 - A) * T
    return ("Une usine a deux machines. La machine A fabrique %d %% des pièces et la machine B fabrique le reste. %d %% des pièces de A et %d %% des pièces de B sont sans défaut. On prend une pièce au hasard. On note S l’événement « la pièce est sans défaut ».\n1. Calcule $P(S)$.\n2. Sachant que la pièce est sans défaut, calcule la probabilité qu’elle vienne de A (fraction irréductible)." % (m, p, q),
            "1. $P(S) = %s \\times %s + %s \\times %s = %s$\n2. $P_S(A) = \\frac{P(A \\cap S)}{P(S)} = \\frac{%s}{%s} = %s$" % (n(A), n(S), n(1 - A), n(T), n(t), n(A * S), n(t), fr(A * S / t)))
# ---------------- Physique-Chimie ----------------
def p3_poids(r):
    m, g = r.choice([2, 5, 12, 25, 60]), 10
    return ("Un sac a une masse de %d kg. On prend g = 10 N/kg.\n1. Écris la relation entre le poids et la masse.\n2. Calcule le poids du sac.\n3. Sur la Lune, g = 1,6 N/kg. Donne la masse et le poids du sac sur la Lune." % m, "1. P = m × g\n2. P = %d × 10 = %d N\n3. La masse ne change pas : %d kg. P = %d × 1,6 = %s N." % (m, m * 10, m, m, n(m * 1.6)))
def p3_ener(r):
    p, h, j = r.choice([60, 75, 100, 150]), r.choice([4, 5, 6]), 30; e = p * h * j / 1000
    return ("Une lampe de puissance %d W fonctionne %d heures par jour pendant 30 jours.\n1. Calcule l’énergie consommée en kWh.\n2. Le kWh coûte 80 F. Calcule la dépense." % (p, h), "1. E = P × t = %s kW × %d h = %s kWh.\n2. Dépense : %s × 80 = %s F." % (n(p / 1000), h * j, n(e), n(e), n(e * 80)))
def p3_ohm(r):
    i, R = r.choice([.2, .3, .4, .5]), r.choice([10, 20, 30, 50])
    return ("Un conducteur ohmique de résistance %d Ω est traversé par un courant d’intensité %s mA.\n1. Convertis l’intensité en ampères.\n2. Calcule la tension à ses bornes." % (R, n(i * 1000)), "1. %s mA = %s A\n2. Loi d’Ohm : U = R × I = %d × %s = %s V" % (n(i * 1000), n(i), R, n(i), n(R * i)))
def p1_travail(r):
    m, h, t = r.choice([10, 20, 25, 50]), r.choice([2, 4, 5, 8]), r.choice([4, 5, 10]); W = m * 10 * h
    return ("Une grue soulève verticalement et à vitesse constante une charge de %d kg sur une hauteur de %d m en %d s. (g = 10 N/kg)\n1. Calcule le travail du poids de la charge.\n2. Calcule la puissance de la force exercée par la grue." % (m, h, t), "1. La charge monte : W(P) = − m × g × h = − %d × 10 × %d = −%s J.\n2. À vitesse constante, le travail de la force de la grue est +%s J. Puissance : %s ÷ %d = %s W." % (m, h, n(W), n(W), n(W), t, n(W / t)))
def pt_ph(r):
    k = r.choice([2, 3, 4]); V = r.choice([100, 200, 500])
    return ("Une solution d’acide chlorhydrique (acide fort) a une concentration $C = 10^{-%d}$ mol/L.\n1. Calcule son pH.\n2. Calcule la quantité de matière d’acide contenue dans %d mL de solution." % (k, V), "1. Acide fort : $pH = -\\log C = %d$\n2. $n = C \\times V = 10^{-%d} \\times %s = %s \\times 10^{-%d}$ mol" % (k, k, n(V / 1000), n(V / 100), k + 1))
def pt_newton(r):
    m, a = r.choice([2, 4, 5]), r.choice([2, 3]); f = r.choice([1, 2, 4]); FF = m * a + f; t = r.choice([3, 4, 5])
    return ("Un solide de masse %d kg part du repos sur un plan horizontal. Il est tiré par une force horizontale de %d N et subit des frottements de %d N.\n1. Énonce le théorème du centre d’inertie.\n2. Calcule l’accélération du solide.\n3. Calcule sa vitesse et la distance parcourue au bout de %d s." % (m, FF, f, t),
            "1. Dans un référentiel galiléen, la somme des forces extérieures est égale au produit de la masse par l’accélération du centre d’inertie : $\\sum \\vec{F} = m\\vec{a}$.\n2. Sur l’axe du mouvement : %d − %d = %d × a, donc a = %d m/s².\n3. v = a × t = %d × %d = %d m/s et d = ½ × a × t² = %s m." % (FF, f, m, a, a, t, a * t, n(a * t * t / 2)))
def p2_mol(r):
    nom, f, M = r.choice([("d’eau", "H₂O", 18), ("de dioxyde de carbone", "CO₂", 44), ("de méthane", "CH₄", 16)]); k = r.choice([.5, 2, 3, .25])
    return ("On donne les masses molaires atomiques en g/mol : H = 1 ; C = 12 ; O = 16.\n1. Calcule la masse molaire moléculaire %s (%s).\n2. Calcule la quantité de matière contenue dans %s g de ce corps." % (nom, f, n(M * k)), "1. M(%s) = %d g/mol\n2. n = m ÷ M = %s ÷ %d = %s mol" % (f, M, n(M * k), M, n(k)))
def p2_qmv(r):
    m, v = r.choice([900, 1000, 1200]), r.choice([36, 54, 72, 90])
    return ("Une voiture de masse %s kg roule à %d km/h.\n1. Convertis la vitesse en m/s.\n2. Calcule la valeur de sa quantité de mouvement." % (n(m), v), "1. %d ÷ 3,6 = %s m/s\n2. p = m × v = %s × %s = %s kg·m/s" % (v, n(v / 3.6), n(m), n(v / 3.6), n(m * v / 3.6)))

# (niveau, matière, séries ("" = toutes), difficulté, leçon, fonction)
M, P = "Mathématiques", "Physique-Chimie"
CALCUL = [
 ("6e", M, "", 1, "Fractions", m6_frac), ("6e", M, "", 1, "Nombres décimaux", m6_dec), ("6e", M, "", 2, "Proportionnalité", m6_prop), ("6e", M, "", 2, "Périmètre du rectangle", m6_rect), ("6e", M, "", 3, "Problème de la vie courante", m6_marche),
 ("5e", M, "", 1, "Nombres décimaux relatifs", m5_rel), ("5e", M, "", 1, "Triangles", m5_tri), ("5e", M, "", 2, "Fractions", m5_frac), ("5e", M, "", 2, "Nombres premiers", m5_pdec), ("5e", M, "", 3, "Proportionnalité et pourcentages", m5_pct),
 ("4e", M, "", 1, "Produit de nombres relatifs", m4_prod), ("4e", M, "", 1, "Nombres rationnels", m4_ratio), ("4e", M, "", 2, "Calcul littéral", m4_dev), ("4e", M, "", 2, "Équations", m4_eq), ("4e", M, "", 3, "Mise en équation d’un problème", m4_pb),
 ("3e", M, "", 1, "Racines carrées", m3_rac), ("3e", M, "", 1, "Triangle rectangle", m3_pyth), ("3e", M, "", 2, "Calcul littéral", m3_id), ("3e", M, "", 2, "Propriété de Thalès", m3_thal), ("3e", M, "", 3, "Système de deux équations", m3_sys),
 ("2nde", M, "", 1, "Intervalles et valeur absolue", m2_int), ("2nde", M, "C", 1, "Produit scalaire", m2_scal), ("2nde", M, "C", 2, "Vecteurs et points du plan", m2_vec), ("2nde", M, "C", 3, "Polynômes du second degré", m2_trin),
 ("1ère", M, "", 1, "Équation du second degré", m1_eq2), ("1ère", M, "", 2, "Dénombrement", m1_comb), ("1ère", M, "CD", 2, "Suites arithmétiques", m1_suite), ("1ère", M, "CD", 3, "Dérivation et variations", m1_deriv),
 ("Terminale", M, "", 1, "Limite d’une fonction rationnelle", mt_lim), ("Terminale", M, "", 1, "Logarithme et exponentielle", mt_ln), ("Terminale", M, "CD", 1, "Nombres complexes", mt_cplx), ("Terminale", M, "", 2, "Calcul intégral", mt_int), ("Terminale", M, "", 2, "Probabilité conditionnelle", mt_proba), ("Terminale", M, "CD", 3, "Suites récurrentes", mt_suite),
 ("3e", P, "", 1, "Masse et poids", p3_poids), ("3e", P, "", 2, "Loi d’Ohm", p3_ohm), ("3e", P, "", 3, "Puissance et énergie électriques", p3_ener),
 ("2nde", P, "C", 1, "Quantité de mouvement", p2_qmv), ("2nde", P, "", 2, "Mole et masse molaire", p2_mol),
 ("1ère", P, "CD", 2, "Travail et puissance d’une force", p1_travail),
 ("Terminale", P, "CD", 1, "pH d’une solution d’acide fort", pt_ph), ("Terminale", P, "CD", 3, "Mouvement du centre d’inertie", pt_newton),
]
