F = []
def f(niv, titre, texte): F.append((niv, titre, texte.strip()))
N = ["3e"]
f(N, "Calcul littéral (3e)", """
Développer : k(a+b)=ka+kb ; (a+b)(c+d)=ac+ad+bc+bd.
Identités remarquables : (a+b)²=a²+2ab+b² ; (a−b)²=a²−2ab+b² ; (a+b)(a−b)=a²−b².
Factoriser : transformer une somme en produit. Méthodes : facteur commun (ax+ay=a(x+y)) ; identité remarquable (x²−9=(x−3)(x+3) ; x²+6x+9=(x+3)²).
Équation produit nul : A×B=0 équivaut à A=0 ou B=0. Exemple : (x−2)(3x+1)=0 donne x=2 ou x=−1/3.
Fraction rationnelle : on la simplifie après avoir factorisé le numérateur et le dénominateur ; condition d'existence : le dénominateur est différent de 0. Exemple : (x²−4)/(x−2)=x+2 pour x≠2.
""")
f(N, "Propriété de Thalès dans un triangle (3e)", """
Propriété directe : dans un triangle ABC, si M est sur (AB), N sur (AC) et (MN)//(BC), alors AM/AB=AN/AC=MN/BC.
Réciproque : si les points A, M, B et A, N, C sont alignés dans le même ordre et si AM/AB=AN/AC, alors (MN)//(BC).
Pour justifier que deux droites sont parallèles, on calcule les deux rapports. Exemple : AE=9, AB=6, AF=7,5, AC=5 : AB/AE=6/9=2/3 et AC/AF=5/7,5=2/3, donc (BC)//(EF).
Pour calculer BC : BC/EF=AB/AE, donc BC=EF×AB/AE.
Contraposée : si les rapports sont différents, les droites ne sont pas parallèles.
""")
f(N, "Racines carrées (3e)", """
Définition : pour a≥0, √a est le nombre positif dont le carré est a. (√a)²=a ; √(a²)=|a|.
Propriétés (a≥0, b≥0) : √(ab)=√a×√b ; √(a/b)=√a/√b (b>0). Mais √(a+b)≠√a+√b.
Simplifier : √50=√(25×2)=5√2 ; √18=3√2.
Écrire sans radical au dénominateur : 1/√a=√a/a. Avec un conjugué : 1/(a+√b)=(a−√b)/(a²−b). Exemple : 1/(3−√2)=(3+√2)/(9−2)=(3+√2)/7.
Calculer (a+b√2)² : a²+2ab√2+2b² ; on obtient une forme p+q√2. Exemple : B=1−3√2 donne B²=1−6√2+18=19−6√2.
Équation x²=a : si a>0, deux solutions √a et −√a ; si a=0, x=0 ; si a<0, aucune solution.
Comparer deux nombres positifs : comparer leurs carrés.
""")
f(N, "Triangle rectangle : Pythagore et trigonométrie (3e)", """
Pythagore : dans un triangle ABC rectangle en A, BC²=AB²+AC². Réciproque : si BC²=AB²+AC², alors le triangle est rectangle en A. Contraposée : si l'égalité est fausse, le triangle n'est pas rectangle.
Trigonométrie (angle aigu) : cos = côté adjacent / hypoténuse ; sin = côté opposé / hypoténuse ; tan = côté opposé / côté adjacent. On a cos²+sin²=1 et tan=sin/cos.
Valeurs remarquables : 30° : cos=√3/2, sin=1/2, tan=√3/3 ; 45° : cos=sin=√2/2, tan=1 ; 60° : cos=1/2, sin=√3/2, tan=√3.
Calcul d'une longueur : choisir le rapport qui contient la donnée et l'inconnue. Calcul d'un angle : utiliser la calculatrice (touche cos⁻¹, sin⁻¹ ou tan⁻¹).
Cercle circonscrit : le centre du cercle circonscrit à un triangle rectangle est le milieu de l'hypoténuse. Un triangle inscrit dans un cercle dont un côté est un diamètre est rectangle.
""")
f(N, "Calcul numérique : intervalles, encadrements, puissances, pourcentages (3e)", """
Intervalles : [a;b] (a≤x≤b), ]a;b[ (a<x<b), [a;+∞[ , ]−∞;b]. L'amplitude de [a;b] est b−a. Exemple : l'amplitude de [1;√7] est √7−1. Intersection (∩) et réunion (∪) d'intervalles.
Valeur approchée : par défaut ou par excès, à 10⁻ⁿ près. Encadrement d'amplitude 10⁻ⁿ. Arrondi : on regarde le chiffre suivant (5 ou plus : on augmente). Troncature : on coupe.
Puissances : aᵐ×aⁿ=aᵐ⁺ⁿ ; aᵐ/aⁿ=aᵐ⁻ⁿ ; (aᵐ)ⁿ=aᵐⁿ ; a⁻ⁿ=1/aⁿ ; (ab)ⁿ=aⁿbⁿ. Notation scientifique : a×10ⁿ avec 1≤a<10.
Ordre de grandeur et comparaison : on compare par différence, quotient ou carré.
Pourcentages : p % de A égale A×p/100 ; augmentation de p % : multiplier par 1+p/100 ; baisse de p % : multiplier par 1−p/100 ; pourcentage d'évolution : (valeur finale − valeur initiale)/valeur initiale ×100.
Vitesse : v=d/t ; d=v×t ; t=d/v. Conversion : 1 m/s=3,6 km/h.
""")
f(N, "Angles inscrits (3e)", """
Un angle inscrit a son sommet sur le cercle et ses côtés coupent le cercle. L'angle au centre associé intercepte le même arc.
Propriété : un angle inscrit mesure la moitié de l'angle au centre qui intercepte le même arc (l'angle au centre est le double de l'angle inscrit).
Conséquences : deux angles inscrits qui interceptent le même arc sont égaux ; un angle inscrit qui intercepte un diamètre est un angle droit (le triangle est rectangle).
Quadrilatère inscrit dans un cercle : ses angles opposés sont supplémentaires (leur somme vaut 180°).
Polygone régulier à n côtés : l'angle au centre mesure 360°/n (hexagone : 60° ; pentagone : 72°).
Tangente à un cercle : perpendiculaire au rayon au point de contact.
""")
f(N, "Vecteurs (3e)", """
Un vecteur AB est défini par une direction, un sens et une norme (longueur AB). AB=CD équivaut à ABDC parallélogramme (éventuellement aplati).
Relation de Chasles : AB+BC=AC. Vecteur opposé : BA=−AB. Somme de deux vecteurs de même origine : règle du parallélogramme.
Milieu : I est le milieu de [AB] si et seulement si AI=IB, ou AI=½AB.
Produit par un réel k : kAB a la même direction que AB ; même sens si k>0, sens contraire si k<0 ; norme |k|×AB.
Colinéarité : AB et AC sont colinéaires s'il existe k tel que AC=kAB ; alors A, B, C sont alignés. Deux droites (AB) et (CD) sont parallèles si AB et CD sont colinéaires.
""")
f(N, "Équations et inéquations dans ℝ (3e)", """
Équation ax+b=0 (a≠0) : x=−b/a. Exemple : 3x−5=7x+3 donne −4x=8, x=−2.
Inéquation ax+b>0 : même méthode, mais on change le sens de l'inégalité quand on multiplie ou divise par un nombre négatif. Exemple : −2x+6≥0 donne x≤3, solution ]−∞;3] .
Équation produit nul : (ax+b)(cx+d)=0 donne ax+b=0 ou cx+d=0.
Équation x²=a (a>0) : x=√a ou x=−√a. Équation avec valeur absolue |x−a|=r : x=a+r ou x=a−r.
Inéquation produit ou quotient : on factorise, on étudie le signe de chaque facteur dans un tableau de signes, puis on conclut. Représenter l'ensemble des solutions sur une droite graduée ou par un intervalle.
Mise en équation d'un problème : choisir l'inconnue, écrire l'équation, résoudre, vérifier, répondre par une phrase.
""")
f(N, "Pyramides et cônes (3e)", """
Volume d'une pyramide : V=(1/3)×B×h (B aire de la base, h hauteur). Volume d'un cône de révolution : V=(1/3)×π×r²×h. Volume du cylindre : π r² h. Volume de la sphère : (4/3)π r³ ; aire : 4π r².
Cône de révolution : génératrice ℓ avec ℓ²=r²+h² ; aire latérale : π×r×ℓ ; patron : un secteur circulaire de rayon ℓ et de longueur d'arc 2πr.
Pyramide régulière : base polygone régulier, faces latérales triangles isocèles égaux ; aire latérale = somme des aires des faces.
Section d'une pyramide ou d'un cône par un plan parallèle à la base : on obtient une réduction de rapport k=SA'/SA ; longueurs × k, aires × k², volumes × k³.
Tronc de pyramide (ou de cône) : volume du tronc = volume de la grande pyramide − volume de la petite. Exemple : hauteur 5 dm, base carrée de côté a : V=(1/3)a²×5.
Unités : 1 dm³=1 litre ; 1 m³=1000 dm³.
""")
f(N, "Statistique (3e)", """
Série statistique : valeurs ou classes, effectifs nᵢ, effectif total N. Fréquence fᵢ=nᵢ/N (en % : ×100).
Moyenne : x̄=(n₁x₁+n₂x₂+…)/N ; pour des classes, on prend le centre de chaque classe (milieu).
Classe modale : la classe de plus grand effectif. Mode : valeur d'effectif maximal. Étendue : plus grande valeur − plus petite. Médiane : valeur qui partage la série en deux groupes de même effectif ; pour des classes, la classe médiane se lit avec les effectifs cumulés.
Effectifs cumulés croissants : on additionne les effectifs au fur et à mesure.
Représentations : diagramme en bâtons, histogramme (aire proportionnelle à l'effectif), diagramme circulaire (angle=fréquence×360°), polygone des effectifs cumulés.
Exemple : classes [0;5[ , [5;10[ , [10;15[ , [15;20[ avec effectifs 19, 18, 18, 5 : N=60 ; classe modale [0;5[.
""")
f(N, "Coordonnées de vecteurs (3e)", """
Dans un repère (O, I, J) : A(x_A ; y_A). Le vecteur AB a pour coordonnées (x_B−x_A ; y_B−y_A).
Milieu I de [AB] : ((x_A+x_B)/2 ; (y_A+y_B)/2).
Somme : (x;y)+(x';y')=(x+x' ; y+y'). Produit par k : k(x;y)=(kx ; ky). Deux vecteurs égaux ont les mêmes coordonnées.
Colinéarité : (x;y) et (x';y') sont colinéaires si et seulement si xy'−x'y=0. Alignement de A, B, C : AB et AC colinéaires.
Distance (repère orthonormé) : AB=√((x_B−x_A)²+(y_B−y_A)²). Norme du vecteur (x;y) : √(x²+y²).
Parallélogramme ABCD : AB=DC. Si AB a pour coordonnées (3;1) alors x_B−x_A=3 et y_B−y_A=1.
""")
f(N, "Équations de droites (3e)", """
Équation réduite : y=ax+b ; a est le coefficient directeur, b l'ordonnée à l'origine. Droite verticale : x=k. Droite horizontale : y=k.
Coefficient directeur de la droite (AB) : a=(y_B−y_A)/(x_B−x_A) (x_A≠x_B). Puis b=y_A−a x_A.
Forme générale : ux+vy+w=0 (u ou v non nul). Exemple : la droite par A(3;0) et B(0;3) a pour coefficient −1 et pour équation y=−x+3, soit x+y−3=0.
Droites parallèles : même coefficient directeur. Droites perpendiculaires (repère orthonormé) : a×a'=−1.
Point d'intersection de deux droites : résoudre le système formé par leurs équations. Un point appartient à une droite si ses coordonnées vérifient l'équation.
""")
f(N, "Applications affines (3e)", """
Application linéaire : f(x)=ax. Application affine : f(x)=ax+b. Représentation graphique : une droite ; pour la tracer, deux points suffisent (par exemple x=0 et x=1).
Sens de variation : a>0 croissante ; a<0 décroissante ; a=0 constante. Exemple : f(x)=10x est croissante.
Déterminer f quand on connaît f(x₁) et f(x₂) : a=(f(x₂)−f(x₁))/(x₂−x₁) et b=f(x₁)−a x₁.
Antécédent de y : résoudre ax+b=y. Image de x : calculer f(x).
Une application linéaire correspond à une proportionnalité : la droite passe par l'origine.
""")
f(N, "Équations et inéquations dans ℝ×ℝ : systèmes (3e)", """
Système de deux équations du premier degré à deux inconnues : { ax+by=c ; a'x+b'y=c' }.
Méthode par substitution : on isole une inconnue dans une équation et on la remplace dans l'autre. Méthode par combinaison : on multiplie les équations pour éliminer une inconnue, puis on additionne ou on soustrait.
Exemple : x−y−1=0 et x+y−3=0 : en additionnant, 2x−4=0, x=2 puis y=1. Solution (2 ; 1).
Interprétation graphique : la solution est le point d'intersection des deux droites. Le système peut n'avoir aucune solution (droites parallèles) ou une infinité (droites confondues).
Inéquation ax+by+c≥0 : le demi-plan limité par la droite ax+by+c=0 ; on teste un point (souvent O) pour savoir quel côté choisir. Système d'inéquations : intersection des demi-plans.
Résolution de problème : choisir deux inconnues, écrire deux équations, résoudre, conclure.
""")
f(N, "Proportionnalité, pourcentages et problèmes de la vie courante (3e)", """
Deux grandeurs sont proportionnelles si on passe de l'une à l'autre en multipliant par un même nombre (coefficient de proportionnalité). Tableau de proportionnalité : produit en croix.
Pourcentage : prendre p % d'une quantité = multiplier par p/100. Hausse de 20 % : multiplier par 1,2 ; baisse de 15 % : par 0,85. Deux évolutions successives : multiplier les coefficients.
Vitesse moyenne : v=d/t. Échelle : distance réelle = distance sur la carte ÷ échelle.
Intérêts simples : I=C×t×n/100 (C capital, t taux, n durée en années).
Partages proportionnels, mélanges, problèmes de prix : on pose une équation ou un système, on résout et on vérifie la cohérence du résultat avec l'énoncé.
""")
