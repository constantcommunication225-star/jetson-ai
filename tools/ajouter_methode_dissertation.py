# -*- coding: utf-8 -*-
"""Ajoute (sans rien effacer d'autre) les fiches de méthode « brouillon » et « dissertation » au corpus.
Peut être relancé : les anciennes versions de ces fiches sont remplacées. Ne lance JAMAIS build_corpus.py."""
import json, sys, pathlib
CORPUS = pathlib.Path(__file__).resolve().parent.parent / "corpus.jsonl"
PREFIXE = "Méthodes/Jetson AI/"
BROUILLON = """LE TRAVAIL AU BROUILLON : RÉSUMÉ DE TEXTE, COMMENTAIRE COMPOSÉ, DISSERTATION (Terminale)

1. RÉSUMÉ DE TEXTE ARGUMENTATIF
- Lire le texte une, deux, voire trois fois pour bien le comprendre (un texte mal compris fausse la fidélité du résumé).
- Avec un crayon de couleur ou un surligneur : souligner ce qui doit être restitué fidèlement (le thème, la thèse, le schéma argumentatif).
- Barrer ce qui doit être supprimé : les exemples illustratifs, les citations, les chiffres, les métaphores.
- Reformuler au brouillon en gardant les mots-clés, en utilisant des synonymes et en transformant la syntaxe. Respecter la taille demandée (par exemple le quart du texte, avec une marge de plus ou moins 10 %).

2. COMMENTAIRE COMPOSÉ
- Se poser trois questions pour trouver les centres d'intérêt : Que dit l'auteur ? (les idées du texte) ; Pourquoi le dit-il ? (l'interprétation, c'est le fond) ; Comment le dit-il ? (les figures de style et les procédés, c'est la forme).
- Dresser un tableau récapitulatif : centres d'intérêt (un ou deux), axes directeurs, références textuelles (que dit l'auteur ?), outils d'analyse (comment le dit-il ?).
- Choisir pour chaque centre d'intérêt les illustrations les plus éloquentes, les plus fortes.
- Prévoir une conclusion partielle entre les centres d'intérêt : elle ferme le premier et annonce le second.

3. DISSERTATION LITTÉRAIRE
Le travail de brouillon, c'est d'abord la COMPRÉHENSION DU SUJET, puis le PLAN DÉTAILLÉ (voir la fiche « Dissertation littéraire : les étapes du brouillon à la rédaction »). Il faut toujours faire le plan détaillé au brouillon avant de passer à la rédaction définitive.
"""
ETAPES = """DISSERTATION LITTÉRAIRE : LES ÉTAPES DU BROUILLON À LA RÉDACTION (méthode, Terminale)

ÉTAPE 1 : COMPRÉHENSION DU SUJET (travail de brouillon)
1. Le thème : de quoi parle le sujet.
2. La thèse : ce que l'auteur affirme. Il faut la connaître, car c'est elle qui sert à construire la problématique.
3. Le sens contextuel des mots clés (les mots soulignés dans le sujet) : on explique chaque mot dans le contexte (exemple : « se donner du plaisir » = se divertir).
4. La reformulation : le sujet dit avec ses propres mots, sans changer le sens.
5. La problématique : une série de questions qui s'appuient sur la thèse (exemples : « Dans quelle mesure… ? », « De quel plaisir s'agit-il ? », « En quoi… ? »).
6. La recherche et l'annonce du plan : le libellé du sujet impose le type de plan. « Expliquez et illustrez » donne un plan explicatif ; une thèse à discuter donne un plan dialectique ; une liste d'avantages ou d'aspects donne un plan inventaire ; une comparaison donne un plan comparatif. Dans un plan inventaire, on ne remet jamais la thèse en cause (pas de thèse, antithèse, synthèse).

ÉTAPE 2 : LE PLAN DÉTAILLÉ
Les parties et les sous-parties, avec pour chaque idée des exemples précis tirés d'œuvres (romans, poèmes, pièces de théâtre), une conclusion partielle et une transition entre les parties.

ÉTAPE 3 : LA RÉDACTION
- L'introduction en quatre temps : (1) amener le sujet (une idée générale, un constat, une citation, une réflexion sur un genre littéraire) ; (2) poser le sujet (le recopier s'il est court, le reformuler s'il est long) ; (3) dégager la problématique ; (4) annoncer le plan. Dans l'introduction : pas de détours, pas de verbiage, pas de définitions juxtaposées, pas de justification du sujet, pas de discussion (tout cela se fait dans le développement).
- Le développement : on suit le plan annoncé, étape par étape. Chaque idée est illustrée par des exemples précis expliqués, tirés d'œuvres littéraires. Toute citation est entre guillemets avec le nom de son auteur. On passe d'une partie à l'autre par une transition (un pont logique qui annonce l'élément suivant). Phrases courtes et correctes, mots simples et précis.
- La conclusion : le bilan (ce qu'on a montré), l'avis personnel, l'ouverture (une question qui élargit la réflexion).

ÉVALUATION : qualité de la culture personnelle, qualité de l'expression et efficacité de l'argumentation, pertinence et justesse de la réflexion.
"""
EXEMPLE = """DISSERTATION LITTÉRAIRE : EXEMPLE COMPLET DE CORRECTION (modèle rédigé selon la méthode du cours)
Sujet (BAC 2006, séries A, B, C, D, E, H) : « En tant qu'écrivain, en tant que poète, je pense que le but ultime de la vie d'un homme c'est de créer des œuvres de beauté, et c'est à travers ces créations qu'on participe à l'éternité de la vie. » Expliquez et illustrez cette opinion de l'écrivain-poète sénégalais Léopold Sédar Senghor sur la production littéraire, en vous appuyant sur les œuvres lues ou étudiées.

I. COMPRÉHENSION DU SUJET
1. Thème : la production littéraire (la création d'œuvres de beauté) ; le sens de la vie d'un écrivain et la durée des œuvres.
2. Thèse : le but ultime de la vie d'un homme est de créer des œuvres de beauté, et c'est par elles qu'on participe à l'éternité de la vie.
3. Sens contextuel des mots clés : but ultime = la raison d'être la plus haute ; créer des œuvres de beauté = produire des œuvres littéraires soignées dans leur forme (images, rythme, musicalité) et fortes dans leur fond ; participer à l'éternité de la vie = par ses œuvres, l'homme survit à sa mort et contribue à la mémoire et à la continuité de l'humanité.
4. Reformulation : selon Senghor, l'écrivain donne tout son sens à sa vie en créant des œuvres belles, et ces œuvres, qui lui survivent, l'inscrivent dans la durée de l'humanité.
5. Problématique : En quoi la création d'œuvres de beauté est-elle le but ultime d'une vie d'écrivain ? Comment ces œuvres permettent-elles de participer à l'éternité de la vie ?
6. Annonce du plan (plan explicatif, car le libellé dit « expliquez et illustrez ») : 1. Créer des œuvres de beauté : la raison d'être de l'écrivain. 2. L'œuvre de beauté : un moyen de participer à l'éternité de la vie.

II. PLAN DÉTAILLÉ (à titre indicatif)
Première partie : créer des œuvres de beauté, la raison d'être de l'écrivain.
- La beauté de la forme : images, rythme, musicalité. Exemples : « Femme noire » de Senghor (Chants d'ombre) ; « À une passante » dans Les Fleurs du mal de Baudelaire.
- La beauté du fond : l'œuvre belle porte un message, une vision du monde, une dignité. Exemples : Cahier d'un retour au pays natal d'Aimé Césaire (la dignité du peuple noir) ; Les soleils des indépendances de Kourouma (une langue africaine travaillée en français).
- La création donne un sens à la vie de l'écrivain : elle est son combat et sa raison d'être.
Conclusion partielle et transition : l'écrivain crée la beauté, mais que devient son œuvre quand il disparaît ?
Deuxième partie : l'œuvre de beauté, un moyen de participer à l'éternité de la vie.
- L'œuvre survit à son auteur. Exemples : Dom Juan de Molière et Candide de Voltaire, encore lus et joués ; Ronsard promet l'immortalité à celle qu'il chante.
- L'œuvre garde la mémoire d'un peuple et transmet ses valeurs. Exemple : Soundjata ou l'épopée mandingue de Djibril Tamsir Niane.
- L'œuvre universelle rapproche les hommes à travers le temps et l'espace. Exemples : L'aventure ambiguë de Cheikh Hamidou Kane ; Les Contemplations de Victor Hugo.
Conclusion partielle.

III. EXEMPLE DE RÉDACTION
Introduction : Depuis toujours, les hommes de lettres s'interrogent sur le sens de leur vocation : écrire pour distraire, pour instruire, pour combattre, ou simplement pour laisser une trace ? Dans cette réflexion, le poète sénégalais Léopold Sédar Senghor déclare : « En tant qu'écrivain, en tant que poète, je pense que le but ultime de la vie d'un homme c'est de créer des œuvres de beauté, et c'est à travers ces créations qu'on participe à l'éternité de la vie. » Autrement dit, pour lui, l'écrivain trouve le sens de son existence dans la création d'œuvres belles, et ces œuvres, qui lui survivent, l'inscrivent dans la durée de l'humanité. Admettant cette opinion, nous ne pouvons pourtant nous empêcher de nous interroger : en quoi la création d'œuvres de beauté est-elle le but ultime d'une vie d'écrivain ? Comment ces œuvres permettent-elles de participer à l'éternité de la vie ? Nous répondrons à ces questions en montrant d'abord que créer la beauté est la raison d'être de l'écrivain, puis que l'œuvre belle est un moyen d'accéder à l'éternité.

Première partie : Pour l'écrivain, créer n'est pas un simple passe-temps : c'est un travail exigeant sur la forme comme sur le fond. D'abord, la beauté se loge dans la forme. Le poète cisèle ses images, soigne le rythme et la musicalité de ses vers. Senghor lui-même, dans « Femme noire », célèbre la beauté de la femme africaine dans un chant ample et sensuel. De même, Baudelaire, dans « À une passante » (Les Fleurs du mal), transforme une simple rencontre dans la rue en poème d'une rare intensité. Ensuite, la beauté se trouve dans le fond. Une œuvre belle porte une vision du monde et une dignité. Dans le Cahier d'un retour au pays natal, Aimé Césaire fait de la poésie une arme pour restaurer la dignité du peuple noir et affirmer la négritude. Ahmadou Kourouma, dans Les soleils des indépendances, façonne le français pour y faire entendre la langue malinké : sa création est belle parce qu'elle est neuve et fidèle à son peuple. Ainsi, c'est en créant ces œuvres que l'écrivain donne un sens à sa vie : elle devient son combat et sa raison d'être. Mais que devient cette œuvre quand son auteur disparaît ?

Deuxième partie : L'œuvre belle survit à son auteur. Molière et Voltaire sont morts depuis des siècles, mais Dom Juan et Candide sont toujours lus et joués : leurs auteurs participent encore, par ces œuvres, à la vie des hommes. Ronsard, lui aussi, promettait d'immortaliser par ses vers celle qu'il chantait. L'œuvre garde aussi la mémoire d'un peuple et transmet ses valeurs. Soundjata ou l'épopée mandingue, de Djibril Tamsir Niane, conserve l'histoire de l'Empire du Mali et la transmet de génération en génération : le temps n'efface pas ce qui a été mis en beauté et en mots. Enfin, l'œuvre vraiment belle est universelle. L'aventure ambiguë, de Cheikh Hamidou Kane, pose la question du choc des cultures à tout lecteur, où qu'il soit. Dans Les Contemplations, Victor Hugo exprime la douleur d'avoir perdu sa fille, une douleur que chaque lecteur reconnaît comme la sienne. Par l'œuvre, l'écrivain rejoint ainsi tous les hommes, dans le temps et dans l'espace : c'est cela, participer à l'éternité de la vie.

Conclusion : Au terme de cette réflexion, il apparaît que Senghor a raison de faire de la création de la beauté le but ultime d'une vie d'écrivain : c'est elle qui donne un sens à son travail, et c'est elle qui permet à son œuvre de lui survivre, de garder la mémoire des peuples et de toucher tous les hommes. (Bilan) Pour ma part, je pense que cette idée est juste, à condition que la beauté serve aussi l'homme et ne reste pas un art pour l'art. (Avis personnel) Mais si l'écrivain ne vivait que pour l'éternité, ne risquerait-il pas d'oublier les hommes de son temps, ceux pour qui il écrit d'abord ? (Ouverture)
"""
NOTE = "[Fiche de méthode de Jetson AI, établie d'après les corrigés et la méthodologie du cours de Français Terminale.]\n"
FICHES = [("Le travail au brouillon : résumé de texte, commentaire composé, dissertation", "cours", BROUILLON),
          ("Dissertation littéraire : les étapes du brouillon à la rédaction (compréhension du sujet, plan détaillé, introduction, développement, conclusion)", "cours", ETAPES),
          ("Dissertation littéraire : exemple complet de correction (sujet Senghor, BAC 2006)", "cours", EXEMPLE)]
def main():
    rows = [json.loads(l) for l in CORPUS.read_text(encoding="utf8").splitlines() if l.strip()]
    avant = len(rows)
    rows = [r for r in rows if not str(r.get("source", "")).startswith(PREFIXE)]
    nid = max(r["id"] for r in rows) + 1
    for titre, typ, txt in FICHES:
        rows.append({"matiere": "Français", "discipline": "Français", "niveau": "Terminale", "lecon": titre, "type": typ, "source": PREFIXE + titre[:60] + ".pdf", "texte": NOTE + txt, "id": nid}); nid += 1
    CORPUS.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf8")
    print("corpus : %d -> %d extraits" % (avant, len(rows)))
main()
