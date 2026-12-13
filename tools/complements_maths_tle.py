F = []
def f(niv, titre, texte): F.append((niv, titre, texte.strip()))
T = ["Terminale"]
f(T, "Limites et continuité (Terminale)", """
Limites usuelles : lim(x→+∞) xⁿ=+∞ ; lim(x→+∞) 1/xⁿ=0 ; lim(x→+∞) √x=+∞ ; lim(x→0⁺) 1/x=+∞ ; lim(x→0⁻) 1/x=−∞.
Polynôme en ±∞ : même limite que son terme de plus haut degré. Fraction rationnelle en ±∞ : même limite que le quotient des termes de plus haut degré.
Formes indéterminées : ∞−∞, 0×∞, ∞/∞, 0/0 : on factorise, on simplifie, ou on multiplie par l'expression conjuguée (pour les racines).
Théorèmes : comparaison (si f≥g et lim g=+∞ alors lim f=+∞) ; encadrement (« des gendarmes ») : si g≤f≤h et lim g=lim h=ℓ alors lim f=ℓ.
Asymptotes : lim(x→a) f(x)=±∞ : droite x=a asymptote verticale ; lim(x→±∞) f(x)=b : droite y=b asymptote horizontale ; lim (f(x)−(ax+b))=0 : droite y=ax+b asymptote oblique.
Continuité : f est continue en a si lim(x→a) f(x)=f(a). Les polynômes, les fractions rationnelles (sur leur domaine), √x, sin, cos, exp et ln sont continues sur leur domaine.
Théorème des valeurs intermédiaires : si f est continue sur [a;b], tout réel k compris entre f(a) et f(b) a au moins un antécédent. Théorème de la bijection : si f est continue et strictement monotone sur I, alors f réalise une bijection de I sur f(I) ; si de plus f(a)f(b)<0, l'équation f(x)=0 a une solution unique dans [a;b]. La fonction réciproque a une courbe symétrique par rapport à la droite y=x.
""")
f(T, "Dérivabilité et étude de fonctions (Terminale)", """
Nombre dérivé : f'(a)=lim(h→0) (f(a+h)−f(a))/h. Tangente en A(a;f(a)) : y=f'(a)(x−a)+f(a).
Dérivées usuelles : (k)'=0 ; (xⁿ)'=nxⁿ⁻¹ ; (1/x)'=−1/x² ; (√x)'=1/(2√x) ; (sin x)'=cos x ; (cos x)'=−sin x ; (eˣ)'=eˣ ; (ln x)'=1/x.
Opérations : (u+v)'=u'+v' ; (uv)'=u'v+uv' ; (u/v)'=(u'v−uv')/v² ; pour une composée : (f(u))'=u'×f'(u). Exemples : (eᵘ)'=u'eᵘ ; (ln u)'=u'/u ; (uⁿ)'=n u' uⁿ⁻¹.
Variations : f'>0 sur un intervalle : f strictement croissante ; f'<0 : strictement décroissante. Si f' s'annule en changeant de signe, f admet un extremum local.
Étude complète d'une fonction : domaine, limites aux bornes (asymptotes), dérivée, signe de f', tableau de variations, tangentes remarquables, point d'inflexion (f'' s'annule en changeant de signe), courbe. Position relative d'une courbe et d'une asymptote : signe de f(x)−(ax+b).
Inégalité des accroissements finis : si |f'|≤M sur I, alors |f(b)−f(a)|≤M|b−a|. Dérivée d'une réciproque : (f⁻¹)'(y)=1/f'(x) avec y=f(x).
""")
f(T, "Primitives (Terminale)", """
F est une primitive de f sur I si F'=f. Deux primitives diffèrent d'une constante : si F est une primitive, les autres sont F+k.
Primitives usuelles : xⁿ → xⁿ⁺¹/(n+1) (n≠−1) ; 1/x → ln|x| ; 1/x² → −1/x ; 1/√x → 2√x ; eˣ → eˣ ; cos x → sin x ; sin x → −cos x.
Formes composées : u'uⁿ → uⁿ⁺¹/(n+1) ; u'/u → ln|u| ; u'eᵘ → eᵘ ; u'/√u → 2√u ; u'cos u → sin u ; u' sin u → −cos u.
Opérations : une primitive de f+g est F+G ; de kf est kF.
Primitive vérifiant une condition F(x₀)=y₀ : on calcule F+k puis on détermine k.
""")
f(T, "Calcul intégral (Terminale)", """
Intégrale de a à b : ∫ₐᵇ f(x)dx=F(b)−F(a)=[F(x)]ₐᵇ, où F est une primitive de f.
Propriétés : linéarité ∫(αf+βg)=α∫f+β∫g ; Chasles ∫ₐᶜ f=∫ₐᵇ f+∫ᵇᶜ f ; ∫ₐᵃ f=0 ; ∫ᵇₐ f=−∫ₐᵇ f. Positivité : si f≥0 et a≤b, ∫ₐᵇ f≥0 ; si f≤g, ∫f≤∫g.
Aire : si f≥0 sur [a;b], l'aire du domaine entre la courbe, l'axe des abscisses et les droites x=a et x=b est ∫ₐᵇ f(x)dx unités d'aire (u.a.). Entre deux courbes : ∫ (f−g) si f≥g. 1 u.a.=‖i‖×‖j‖ (par exemple 5 cm×5 cm=25 cm²).
Valeur moyenne de f sur [a;b] : (1/(b−a))∫ₐᵇ f.
Intégration par parties : ∫ₐᵇ u'v=[uv]ₐᵇ−∫ₐᵇ uv'. Exemple : ∫ ln x dx=x ln x−x ; ∫ x eˣ dx=(x−1)eˣ.
Volume d'un solide de révolution autour de (Ox) : V=π∫ₐᵇ (f(x))²dx.
""")
f(T, "Fonction logarithme népérien (Terminale)", """
ln est la primitive de 1/x sur ]0;+∞[ qui s'annule en 1. ln 1=0 ; ln e=1.
Propriétés (a>0, b>0) : ln(ab)=ln a+ln b ; ln(a/b)=ln a−ln b ; ln(1/a)=−ln a ; ln(aⁿ)=n ln a ; ln √a=½ ln a.
Variation : ln est strictement croissante sur ]0;+∞[ ; ln a<ln b équivaut à a<b ; ln x=y équivaut à x=eʸ. ln x>0 équivaut à x>1.
Limites : lim(x→+∞) ln x=+∞ ; lim(x→0⁺) ln x=−∞ ; lim(x→+∞) (ln x)/x=0 ; lim(x→0⁺) x ln x=0 ; lim(x→0) ln(1+x)/x=1.
Dérivée : (ln x)'=1/x ; (ln u)'=u'/u (u>0).
Équations et inéquations : ln(f(x))=ln(g(x)) équivaut à f(x)=g(x) avec f,g>0 ; on vérifie toujours le domaine.
Logarithme décimal : log x=ln x/ln 10. Exemple : 2ⁿ>10⁶ équivaut à n>6 ln 10/ln 2≈19,9 ; donc n≥20.
""")
f(T, "Fonctions exponentielles et fonctions puissances (Terminale)", """
exp est la bijection réciproque de ln : eˣ>0 pour tout réel x ; e⁰=1 ; e¹=e ; ln(eˣ)=x ; e^(ln x)=x (x>0).
Propriétés : eᵃ⁺ᵇ=eᵃeᵇ ; eᵃ⁻ᵇ=eᵃ/eᵇ ; e⁻ᵃ=1/eᵃ ; (eᵃ)ⁿ=eⁿᵃ.
Variation : exp strictement croissante ; eᵃ<eᵇ équivaut à a<b. Dérivée : (eˣ)'=eˣ ; (eᵘ)'=u'eᵘ.
Limites : lim(x→+∞) eˣ=+∞ ; lim(x→−∞) eˣ=0 ; lim(x→+∞) eˣ/xⁿ=+∞ ; lim(x→−∞) xⁿeˣ=0 ; lim(x→0) (eˣ−1)/x=1 (croissances comparées : l'exponentielle l'emporte sur toute puissance).
Équations : eᵘ=eᵛ équivaut à u=v ; eˣ=k (k>0) équivaut à x=ln k. Équation du second degré en X=eˣ : poser X et résoudre, en gardant X>0.
Fonctions puissances : aˣ=eˣ ln a (a>0) ; xᵅ=eᵅ ln x (x>0) ; dérivée (xᵅ)'=αxᵅ⁻¹.
Exemple : f(x)=(−2x+1)eˣ ; f'(x)=−2eˣ+(−2x+1)eˣ=(−2x−1)eˣ ; f est croissante sur ]−∞;−1/2] puis décroissante.
""")
f(T, "Suites numériques (Terminale)", """
Suite arithmétique de raison r : uₙ₊₁=uₙ+r ; uₙ=u₀+nr ; somme des n+1 premiers termes S=(n+1)(u₀+uₙ)/2.
Suite géométrique de raison q : uₙ₊₁=q uₙ ; uₙ=u₀qⁿ ; somme S=u₀(1−qⁿ⁺¹)/(1−q) (q≠1). Exemple : a₁=90 000 et aₙ₊₁=1,03 aₙ donne aₙ=90 000×1,03ⁿ⁻¹.
Pour démontrer qu'une suite (vₙ) est géométrique : montrer que vₙ₊₁/vₙ est constant (ou vₙ₊₁=q vₙ). Arithmétique : vₙ₊₁−vₙ=r.
Limite de qⁿ : 0 si −1<q<1 ; +∞ si q>1 ; pas de limite si q≤−1.
Suite arithmético-géométrique uₙ₊₁=a uₙ+b (a≠1) : on cherche ℓ=b/(1−a) (point fixe) ; vₙ=uₙ−ℓ est géométrique de raison a ; uₙ=ℓ+aⁿ(u₀−ℓ).
Raisonnement par récurrence : initialisation (la propriété est vraie au rang 0), hérédité (si vraie au rang n, alors vraie au rang n+1), conclusion.
Monotonie : étudier le signe de uₙ₊₁−uₙ. Théorème : toute suite croissante majorée converge ; toute suite décroissante minorée converge. Suite uₙ₊₁=f(uₙ) : si elle converge, sa limite ℓ vérifie f(ℓ)=ℓ.
Suites adjacentes : l'une croissante, l'autre décroissante, avec uₙ−vₙ→0 : elles convergent vers la même limite.
""")
f(T, "Probabilité conditionnelle, dénombrement et variable aléatoire (Terminale)", """
Dénombrement : nombre de permutations de n objets n! ; arrangements Aₙᵖ=n!/(n−p)! (ordre important) ; combinaisons Cₙᵖ=n!/(p!(n−p)!) (ordre sans importance) ; Cₙᵖ=Cₙⁿ⁻ᵖ ; Cₙ⁰=1.
Probabilité : P(A∪B)=P(A)+P(B)−P(A∩B) ; P(Ā)=1−P(A). En équiprobabilité, P(A)=nombre de cas favorables / nombre de cas possibles.
Probabilité conditionnelle : P_A(B)=P(A∩B)/P(A). Donc P(A∩B)=P(A)×P_A(B). Formule des probabilités totales : P(B)=P(A)P_A(B)+P(Ā)P_Ā(B). Formule de Bayes : P_B(A)=P(A)P_A(B)/P(B).
Exemple : P(A)=0,6 ; P_A(B)=0,7 ; P_Ā(B)=0,4 : P(A∩B)=0,42 ; P(B)=0,42+0,4×0,4=0,58 ; P_B(A)=0,42/0,58≈0,72.
Indépendance : A et B sont indépendants si P(A∩B)=P(A)P(B).
Variable aléatoire X : loi de probabilité (tableau des xᵢ et pᵢ avec Σpᵢ=1) ; espérance E(X)=Σxᵢpᵢ ; variance V(X)=E(X²)−(E(X))² ; écart-type σ=√V(X). Fonction de répartition F(x)=P(X≤x).
Loi binomiale B(n;p) (n épreuves de Bernoulli indépendantes, succès avec la probabilité p) : P(X=k)=Cₙᵏpᵏ(1−p)ⁿ⁻ᵏ ; E(X)=np ; V(X)=np(1−p).
Probabilité d'au moins un succès en n épreuves : 1−(1−p)ⁿ. Pour trouver n tel que 1−(1−p)ⁿ>0,99, on utilise le logarithme.
""")
f(T, "Nombres complexes : forme algébrique, module, argument, équations (Terminale)", """
i²=−1. Un complexe s'écrit z=a+ib (a partie réelle, b partie imaginaire). Conjugué : z̄=a−ib. z z̄=a²+b².
Module : |z|=√(a²+b²) ; |zz'|=|z||z'| ; |z/z'|=|z|/|z'| ; |z̄|=|z|.
Argument (z≠0) : θ tel que cos θ=a/|z| et sin θ=b/|z| ; z=|z|(cos θ+i sin θ)=r e^(iθ) (forme trigonométrique et exponentielle). arg(zz')=arg z+arg z' ; arg(z/z')=arg z−arg z' ; arg z̄=−arg z.
Formule de Moivre : (cos θ+i sin θ)ⁿ=cos nθ+i sin nθ. Formules d'Euler : cos θ=(e^(iθ)+e^(−iθ))/2 ; sin θ=(e^(iθ)−e^(−iθ))/(2i).
Équation du second degré az²+bz+c=0 (a≠0), Δ=b²−4ac : si Δ>0, deux racines réelles (−b±√Δ)/(2a) ; si Δ=0, une racine double −b/(2a) ; si Δ<0, deux racines complexes conjuguées (−b±i√(−Δ))/(2a).
Racines n-ièmes de l'unité : zₖ=e^(2ikπ/n), k=0,…,n−1. Racines carrées d'un complexe : on pose (x+iy)²=a+ib et on résout.
Exemple : z²−2z+2=0 : Δ=−4 ; z=1+i ou z=1−i.
""")
f(T, "Nombres complexes et géométrie du plan (Terminale)", """
Plan complexe muni d'un repère orthonormé direct (O ; u, v). Le point M d'affixe z=x+iy a pour coordonnées (x ; y) ; le vecteur AB a pour affixe z_B−z_A ; le milieu de [AB] a pour affixe (z_A+z_B)/2.
Distance : AB=|z_B−z_A|. Angle : (AB→, AC→)=arg((z_C−z_A)/(z_B−z_A)). Alignement de A, B, C : (z_C−z_A)/(z_B−z_A) réel. Orthogonalité de (AB) et (AC) : ce quotient est imaginaire pur.
Triangle équilatéral ABC : (z_C−z_A)/(z_B−z_A)=e^(±iπ/3), ou AB=AC=BC.
Transformations : translation de vecteur w : z'=z+w ; homothétie de centre Ω et de rapport k : z'−ω=k(z−ω) ; rotation de centre Ω et d'angle θ : z'−ω=e^(iθ)(z−ω) ; symétrie centrale de centre Ω : z'=2ω−z.
Ensembles de points : |z−a|=r est le cercle de centre A et de rayon r ; |z−a|=|z−b| est la médiatrice de [AB] ; arg(z−a)=θ est une demi-droite d'origine A.
Pour trouver l'image d'un point par une rotation, on calcule z' avec la formule ; pour trouver le centre d'une transformation z'=az+b (a≠1), on résout z=az+b, soit ω=b/(1−a).
""")
f(T, "Statistique à deux variables : nuage de points et ajustement linéaire (Terminale)", """
Série double (xᵢ ; yᵢ), i=1…n. Nuage de points. Point moyen G(x̄ ; ȳ) avec x̄=(Σxᵢ)/n et ȳ=(Σyᵢ)/n.
Variance : V(X)=(Σxᵢ²)/n−x̄². Covariance : cov(X,Y)=(Σxᵢyᵢ)/n−x̄ȳ. Écart-type σ_X=√V(X).
Droite de régression de y en x (moindres carrés) : y=ax+b avec a=cov(X,Y)/V(X) et b=ȳ−a x̄ ; elle passe par G.
Coefficient de corrélation linéaire : r=cov(X,Y)/(σ_X σ_Y), avec −1≤r≤1. Si |r| est proche de 1 (au moins 0,87 environ), l'ajustement linéaire est pertinent ; r>0 : variables liées dans le même sens ; r<0 : sens contraire ; r proche de 0 : pas de lien linéaire.
Prévision : on remplace x dans y=ax+b pour estimer y ; pour trouver quand y s'annule (stock épuisé), on résout ax+b=0 et on arrondit.
Ajustement non linéaire : on pose z=ln y (ajustement exponentiel) ou t=ln x (ajustement logarithmique), puis on fait un ajustement linéaire.
Exemple : stock de cartons (rang du mois x de 1 à 6) : 740, 680, 650, 580, 500, 450 : x̄=3,5 ; ȳ=600 ; V(X)≈2,92 ; cov(X,Y)≈−171,67 ; droite de régression y≈−58,86x+806 ; le stock est épuisé lorsque x≈13,7, c'est-à-dire au rang 14.
""")
f(T, "Équations différentielles (Terminale)", """
y'=ay (a réel) : les solutions sont y(x)=Ceᵃˣ, C réel. Avec la condition y(x₀)=y₀ : C=y₀e^(−ax₀).
y'=ay+b (a≠0) : les solutions sont y(x)=Ceᵃˣ−b/a ; la solution constante est −b/a.
y''+ω²y=0 (ω>0) : les solutions sont y(x)=A cos ωx+B sin ωx, ou y=K cos(ωx+φ).
y''+ay'+by=0 : équation caractéristique r²+ar+b=0 ; si Δ>0, y=C₁e^(r₁x)+C₂e^(r₂x) ; si Δ=0, y=(C₁x+C₂)e^(rx) ; si Δ<0 avec r=α±iβ, y=e^(αx)(C₁cos βx+C₂ sin βx).
Les constantes se déterminent avec les conditions initiales. Applications : désintégration radioactive (y'=−λy), refroidissement, croissance de population.
""")
f(T, "Divisibilité dans ℤ, division euclidienne et congruences (Terminale)", """
a divise b (a|b) s'il existe k entier tel que b=ka. Si a|b et a|c, alors a divise toute combinaison bu+cv.
Division euclidienne de a par b>0 : a=bq+r avec 0≤r<b ; q et r sont uniques.
Congruences : a≡b [n] si n divise a−b ; compatibles avec l'addition et la multiplication : a≡b et c≡d donnent a+c≡b+d et ac≡bd, aᵏ≡bᵏ. Pour trouver le reste de 2²⁰²⁶ modulo 7, on cherche la périodicité des puissances.
Critères : divisible par 2 (dernier chiffre pair), 3 (somme des chiffres divisible par 3), 5 (finit par 0 ou 5), 9 (somme des chiffres divisible par 9), 4 (deux derniers chiffres), 11 (somme alternée).
Nombres premiers : entier ≥2 qui n'a que 1 et lui-même pour diviseurs. Tout entier ≥2 se décompose de façon unique en produit de facteurs premiers. Il y a une infinité de nombres premiers. Un nombre n n'est pas premier s'il a un diviseur premier ≤√n.
""")
f(T, "PGCD, PPCM, théorèmes de Bézout et de Gauss (Terminale)", """
PGCD(a,b) : plus grand diviseur commun. Algorithme d'Euclide : on divise a par b, puis b par le reste, etc. ; le dernier reste non nul est le PGCD.
a et b sont premiers entre eux si PGCD(a,b)=1. Théorème de Bézout : a et b sont premiers entre eux si et seulement s'il existe u et v entiers tels que au+bv=1. Plus généralement au+bv=PGCD(a,b).
Théorème de Gauss : si a divise bc et a est premier avec b, alors a divise c. Corollaire : si a et b sont premiers entre eux et divisent c, alors ab divise c.
PPCM(a,b) : plus petit multiple commun positif ; PGCD(a,b)×PPCM(a,b)=|ab|.
Équation diophantienne ax+by=c : elle a des solutions si et seulement si PGCD(a,b) divise c ; on trouve une solution particulière (algorithme d'Euclide) puis on applique Gauss pour obtenir toutes les solutions : x=x₀+(b/d)k, y=y₀−(a/d)k avec d=PGCD(a,b).
Exemple : PGCD(252,198) : 252=198×1+54 ; 198=54×3+36 ; 54=36×1+18 ; 36=18×2+0 ; le PGCD vaut 18.
""")
f(T, "Barycentre et lignes de niveau (Terminale C)", """
Barycentre de (A,α) et (B,β) avec α+β≠0 : unique point G tel que αGA+βGB=0 ; alors AG=(β/(α+β))AB. G est aligné avec A et B ; si α=β, G est le milieu de [AB].
Barycentre de trois points pondérés (A,α), (B,β), (C,γ) avec α+β+γ≠0 : αGA+βGB+γGC=0. Associativité (barycentre partiel) : on remplace deux points par leur barycentre affecté de la somme des coefficients. Isobarycentre du triangle : centre de gravité, intersection des médianes.
Pour tout point M : αMA+βMB=(α+β)MG.
Lignes de niveau de M ↦ MA²−MB²=k : droite perpendiculaire à (AB). M ↦ MA²+MB²=k : cercle de centre I milieu de [AB] (si l'ensemble n'est pas vide). M ↦ MA/MB=k (k≠1) : cercle d'Apollonius. M ↦ αMA²+βMB²=k : cercle ou droite selon le signe de α+β. M ↦ MA·MB=k : cercle.
Pour déterminer un ensemble de points : on introduit le barycentre G des points pondérés, on réduit l'expression en fonction de MG, puis on reconnaît une droite ou un cercle.
""")
f(T, "Coniques : parabole, ellipse, hyperbole (Terminale C)", """
Une conique est l'ensemble des points M tels que MF/MH=e, où F est le foyer, (D) la directrice (H projeté orthogonal de M sur (D)) et e l'excentricité.
Parabole (e=1) : équation réduite y²=2px ; foyer F(p/2 ; 0) ; directrice x=−p/2 ; sommet O ; axe focal (Ox).
Ellipse (0<e<1) : équation réduite x²/a²+y²/b²=1 (a>b>0) ; c²=a²−b² ; foyers F(±c ; 0) ; e=c/a ; sommets (±a ; 0) et (0 ; ±b) ; la somme MF+MF'=2a.
Hyperbole (e>1) : équation réduite x²/a²−y²/b²=1 ; c²=a²+b² ; foyers F(±c ; 0) ; e=c/a ; asymptotes y=±(b/a)x ; |MF−MF'|=2a.
Tangente en M₀(x₀ ; y₀) : parabole y y₀=p(x+x₀) ; ellipse x x₀/a²+y y₀/b²=1 ; hyperbole x x₀/a²−y y₀/b²=1.
Pour reconnaître une conique : mettre l'équation sous forme réduite (parfois après une translation du repère).
""")
f(T, "Géométrie analytique de l'espace (Terminale C)", """
Repère orthonormé (O ; i, j, k). Vecteur AB (x_B−x_A ; y_B−y_A ; z_B−z_A). Distance AB=√((x_B−x_A)²+(y_B−y_A)²+(z_B−z_A)²).
Produit scalaire u·v=xx'+yy'+zz' ; orthogonalité : u·v=0. Produit vectoriel u∧v=(yz'−zy' ; zx'−xz' ; xy'−yx') ; u∧v est orthogonal à u et à v ; ‖u∧v‖ est l'aire du parallélogramme.
Plan : équation cartésienne ax+by+cz+d=0 ; vecteur normal n(a ; b ; c). Plan passant par A de vecteur normal n : n·AM=0.
Droite : représentation paramétrique x=x_A+at, y=y_A+bt, z=z_A+ct (t réel), où (a;b;c) est un vecteur directeur.
Distance d'un point M₀ à un plan : |ax₀+by₀+cz₀+d|/√(a²+b²+c²).
Sphère de centre Ω(a;b;c) et de rayon R : (x−a)²+(y−b)²+(z−c)²=R².
Positions relatives : deux plans parallèles (normaux colinéaires) ou sécants selon une droite ; une droite et un plan ; une sphère et un plan (cercle si la distance du centre au plan est inférieure à R).
""")
f(T, "Isométries du plan (Terminale C)", """
Une isométrie conserve les distances. Les isométries du plan sont : translations, rotations, symétries orthogonales (axiales) et symétries glissées. Les déplacements (conservent les angles orientés) : translations et rotations. Les antidéplacements : symétries axiales et symétries glissées.
Translation de vecteur w : z'=z+w. Rotation de centre Ω et d'angle θ : z'−ω=e^(iθ)(z−ω). Symétrie centrale : rotation d'angle π. Symétrie orthogonale d'axe (Ox) : z'=z̄.
Composée de deux symétries orthogonales d'axes parallèles : translation de vecteur 2×(vecteur entre les axes). D'axes sécants en O : rotation de centre O d'angle le double de l'angle des axes.
Composée de deux rotations de même centre : rotation de centre Ω et d'angle la somme. Composée de deux rotations d'angles non opposés : rotation d'angle la somme. Si la somme est nulle : translation.
Pour montrer que f=t∘r est une rotation, on écrit son expression complexe z'=az+b avec |a|=1 et a≠1 ; son angle est arg a ; son centre est ω=b/(1−a).
""")
f(T, "Similitudes directes du plan (Terminale C)", """
Une similitude directe est une transformation d'expression complexe z'=az+b, avec a≠0. Elle conserve les angles orientés et multiplie les distances par k=|a| (rapport).
Si a=1 : translation. Si a≠1 : elle a un unique point fixe (centre) Ω d'affixe ω=b/(1−a) ; z'−ω=a(z−ω). Elle se décompose en une rotation de centre Ω et d'angle arg a, suivie d'une homothétie de centre Ω et de rapport |a|.
Propriétés : image d'une droite : droite ; d'un cercle : cercle ; l'aire est multipliée par k². La composée de deux similitudes directes est une similitude directe ; son rapport est le produit des rapports et son angle la somme des angles.
Détermination : une similitude directe est déterminée par l'image de deux points distincts. Si A↦A' et B↦B' : a=(z_B'−z_A')/(z_B−z_A) puis b=z_A'−a z_A.
Reconnaître : si |a|=1, c'est une isométrie (rotation ou translation) ; si a est réel, c'est une homothétie (ou translation).
""")
f(T, "Étude de fonctions pour les séries A1 et A (Terminale)", """
Pour une fonction polynôme ou rationnelle : domaine ; limites aux bornes ; dérivée ; signe de la dérivée ; tableau de variation ; asymptotes ; tracé de la courbe ; équation de la tangente en un point ; position de la courbe et de la tangente ; résolution graphique d'équations f(x)=m.
Exemple : f(x)=(2x²−3x+1)/(x−1) : domaine ℝ∖{1} ; simplification (2x−1)(x−1)/(x−1)=2x−1 pour x≠1 ; la courbe est la droite y=2x−1 privée du point d'abscisse 1.
Fonction rationnelle (ax+b)/(cx+d) : asymptote verticale x=−d/c, asymptote horizontale y=a/c ; dérivée (ad−bc)/(cx+d)².
Équation du second degré : Δ=b²−4ac ; racines (−b±√Δ)/(2a) ; somme −b/a ; produit c/a. Signe de ax²+bx+c : du signe de a à l'extérieur des racines.
Aire, problème d'optimisation (maximiser un bénéfice, minimiser un coût) : on exprime la grandeur en fonction d'une variable, on dérive, on étudie les variations.
""")
