F = []
def f(niv, titre, texte): F.append((niv, titre, texte.strip()))
S = ["2nde"]
f(S, "Ensemble des nombres réels : intervalles, valeur absolue, encadrements (2nde)", """
ℕ⊂ℤ⊂ℚ⊂ℝ. Un rationnel s'écrit p/q ; √2 est irrationnel. Intervalles : [a;b], ]a;b[, [a;+∞[ , ]−∞;b] ; réunion ∪, intersection ∩.
Valeur absolue : |x|=x si x≥0 ; |x|=−x si x<0. Distance de x à a : |x−a|. |x−a|≤r équivaut à a−r≤x≤a+r. |x|=r équivaut à x=r ou x=−r.
Ordre : a≤b équivaut à a+c≤b+c ; en multipliant par un réel négatif, on change le sens. Encadrement, valeur approchée, arrondi, troncature. Opérations sur les puissances et sur les radicaux.
""")
f(S, "Vecteurs et points du plan (2nde)", """
Égalité de vecteurs, relation de Chasles AB+BC=AC, règle du parallélogramme, produit par un réel, colinéarité (u=k v). Milieu I de [AB] : AI=½AB ; avec un repère : I((x_A+x_B)/2 ; (y_A+y_B)/2).
Coordonnées : AB(x_B−x_A ; y_B−y_A) ; u(x;y) et v(x';y') colinéaires si xy'−x'y=0. Barycentre de deux points pondérés ; points alignés ; droites parallèles. Norme : ‖u‖=√(x²+y²) dans un repère orthonormé. Équation de droite : y=mx+p ou ax+by+c=0 ; droite passant par deux points.
""")
f(S, "Symétries, translations et homothéties (2nde)", """
Symétrie centrale de centre I : M' tel que I est le milieu de [MM']. Symétrie orthogonale (axiale) d'axe (D) : (D) est la médiatrice de [MM']. Translation de vecteur u : MM'=u. Elles conservent les distances, les angles, les alignements, les aires ; l'image d'une droite est une droite parallèle (pour symétrie centrale et translation).
Homothétie de centre O et de rapport k : OM'=kOM. Elle multiplie les longueurs par |k| et les aires par k² ; elle conserve les angles et le parallélisme. Si k>0, M' est sur la demi-droite [OM) ; si k<0, de l'autre côté. Composition : deux homothéties de même centre de rapports k et k' : homothétie de rapport kk'. Lien avec le théorème de Thalès.
""")
f(S, "Généralités sur les fonctions (2nde)", """
Fonction numérique f : à chaque x de l'ensemble de définition D_f on associe un unique réel f(x). Image, antécédent. Courbe représentative (C_f) : points (x ; f(x)).
Domaines : polynôme ℝ ; fraction rationnelle : dénominateur différent de 0 ; √u : u≥0.
Parité : f paire si f(−x)=f(x) (courbe symétrique par rapport à l'axe des ordonnées) ; impaire si f(−x)=−f(x) (symétrie par rapport à l'origine). Domaine symétrique par rapport à 0.
Variations : f croissante sur I si x₁<x₂ entraîne f(x₁)≤f(x₂) ; décroissante si f(x₁)≥f(x₂). Maximum, minimum. Tableau de variations. Résolution graphique d'équations f(x)=k et d'inéquations f(x)≥g(x).
Opérations : somme, produit, composée g∘f(x)=g(f(x)).
""")
f(S, "Fonctions polynômes et fractions rationnelles (2nde)", """
Polynôme du second degré ax²+bx+c : Δ=b²−4ac. Racines : x=(−b±√Δ)/(2a) si Δ>0 ; x=−b/(2a) si Δ=0 ; aucune racine réelle si Δ<0. Forme canonique : a[(x+b/(2a))²−Δ/(4a²)]. Somme des racines −b/a, produit c/a. Factorisation a(x−x₁)(x−x₂). Signe : du signe de a à l'extérieur des racines, du signe de −a entre les racines.
Polynôme de degré 3 : si α est racine, on factorise par (x−α). Fraction rationnelle P(x)/Q(x) : domaine Q(x)≠0 ; simplification ; signe par tableau de signes. Division euclidienne de polynômes.
""")
f(S, "Étude de fonctions élémentaires (2nde)", """
x↦ax+b : droite ; croissante si a>0. x↦x² : paire, décroissante sur ]−∞;0], croissante sur [0;+∞[ ; parabole de sommet O. x↦√x : définie sur [0;+∞[, croissante. x↦1/x : définie sur ℝ*, décroissante sur chaque intervalle ; hyperbole, impaire. x↦|x| : paire, décroissante puis croissante, minimum 0.
Fonction x↦ax²+bx+c : sommet d'abscisse −b/(2a) ; maximum si a<0, minimum si a>0. Fonctions x↦a/x+b, x↦√x+b, x↦(ax+b)/(cx+d) : tracé et variations par transformations (translations de courbes).
""")
f(S, "Angles inscrits (2nde)", """
Angle inscrit et angle au centre : l'angle au centre est le double de l'angle inscrit qui intercepte le même arc. Angles inscrits qui interceptent le même arc sont égaux. Un triangle inscrit avec un diamètre pour côté est rectangle. Quadrilatère inscrit : angles opposés supplémentaires ; ensemble des points d'où l'on voit un segment [AB] sous un angle donné : arc capable. Tangente et corde : angle tangentiel égal à l'angle inscrit qui intercepte le même arc.
""")
f(S, "Angles orientés et trigonométrie (2nde)", """
Radian : π rad=180°. Cercle trigonométrique : à chaque réel x correspond un point M(cos x ; sin x). cos²x+sin²x=1 ; tan x=sin x/cos x. Valeurs remarquables en 0, π/6, π/4, π/3, π/2.
Angles associés : cos(−x)=cos x ; sin(−x)=−sin x ; cos(π−x)=−cos x ; sin(π−x)=sin x ; cos(π/2−x)=sin x ; sin(π/2−x)=cos x ; cos(x+π)=−cos x ; sin(x+π)=−sin x. Les fonctions cos et sin sont 2π-périodiques.
Équations : cos x=cos a donne x=a+2kπ ou x=−a+2kπ ; sin x=sin a donne x=a+2kπ ou x=π−a+2kπ. Mesure principale d'un angle : dans ]−π;π]. Angle orienté de deux vecteurs (u,v), relation de Chasles pour les angles.
""")
f(S, "Statistique à une variable (2nde)", """
Série statistique : effectifs, fréquences, effectifs et fréquences cumulés. Caractéristiques de position : moyenne x̄, médiane, quartiles Q₁ et Q₃, mode. De dispersion : étendue, écart interquartile Q₃−Q₁, variance V=(Σnᵢxᵢ²)/N−x̄², écart-type σ=√V. Diagramme en boîte, histogramme, polygone des fréquences cumulées. Pour des classes : centre de classe, médiane par interpolation linéaire sur le polygone des fréquences cumulées.
""")
f(S, "Produit scalaire (2nde)", """
u·v=‖u‖‖v‖cos θ ; en coordonnées (repère orthonormé) u·v=xx'+yy'. u·v=0 équivaut à u et v orthogonaux. u·u=‖u‖². Bilinéarité : u·(v+w)=u·v+u·w. Identités : ‖u+v‖²=‖u‖²+2u·v+‖v‖². Théorème d'Al-Kashi : a²=b²+c²−2bc cos A. Projeté orthogonal : AB·AC=AB×AH avec H projeté de C sur (AB). Applications : cosinus d'un angle, orthogonalité, équation de droite (vecteur normal), ensemble des points M tels que MA·MB=0 (cercle de diamètre [AB]).
""")
f(S, "Équations et inéquations dans ℝ et dans ℝ×ℝ (2nde)", """
Équation ax²+bx+c=0 : discriminant Δ. Équations se ramenant au second degré : bicarrées (poser X=x²), irrationnelles (√u=v : v≥0 et u=v²), avec valeur absolue. Inéquation du second degré : signe du trinôme. Inéquation produit ou quotient : tableau de signes. Systèmes linéaires de deux équations à deux inconnues : substitution, combinaison, déterminant D=ab'−a'b ; si D≠0 solution unique x=(cb'−c'b)/D, y=(ac'−a'c)/D. Inéquation ax+by+c≥0 : demi-plan ; systèmes d'inéquations et programmation linéaire simple.
""")
f(S, "Droites et plans de l'espace (2nde)", """
Un plan est défini par trois points non alignés, ou deux droites sécantes, ou deux droites parallèles. Positions relatives de deux droites : sécantes, parallèles, non coplanaires. D'une droite et d'un plan : sécants, parallèles, droite incluse. De deux plans : parallèles ou sécants selon une droite. Théorème du toit. Orthogonalité : une droite est orthogonale à un plan si elle est orthogonale à deux droites sécantes de ce plan. Sections planes d'un cube, d'un tétraèdre. Volumes usuels : prisme (aire de base × hauteur), pyramide et cône (1/3), sphère (4/3 π r³).
""")
f(S, "Rotations (2nde)", """
Rotation de centre O et d'angle θ : M' tel que OM'=OM et (OM→,OM'→)=θ. Elle conserve les distances, les angles, les alignements et les aires. Image d'un cercle : un cercle de même rayon. Composée de deux rotations de même centre. Cas particuliers : θ=π (symétrie centrale), θ=0 (identité). Rotation d'angle π/3 et triangle équilatéral : si OM'=OM et θ=60°, le triangle OMM' est équilatéral. Construction de l'image d'un point au compas et au rapporteur.
""")
