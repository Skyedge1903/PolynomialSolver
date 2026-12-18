# Les deux « preuves » reconstruites, et la ligne cassée dans chacune

*Aucune trace écrite du raisonnement de l'autre IA n'existe sur cette machine
(vérifié : `Maths/` ne contient que `Dev_wumpus.py`, et `lib/wumpus2.py` a
disparu ; recherche de contenu `BQP` / `NP-complet` / `wumpus` sur tout le
bureau : uniquement des faux positifs `np.` de numpy). Il faut donc
reconstruire. Ce fichier fait ce que ferait un relecteur : le meilleur
argument *possible* à partir de ce script, étape par étape, puis la ligne
exacte où il casse.*

---

## PARTIE I — La preuve reconstruite de `P = NP`

### L'argument, sous sa forme la plus forte

1. **Le problème.** Naviguer dans une grille dont les pièges sont inconnus, en
   ne découvrant le terrain que par des indices locaux, pour traverser la
   grille sans mourir, est un problème difficile. Sous ses formes formelles
   (Wumpus World = POMDP ; « safe path » avec un budget de risques ;
   atteignabilité dans un terrain incertain), il est NP-difficile, voire
   PSPACE-difficile pour les versions avec stratégie.

2. **Le programme décide.** `Dev_wumpus.py` prend un plateau, produit un ordre
   de visite, et n'entre que dans des cellules sûres : mesuré sur 2 581
   entrées (`exp3`) puis 67 158 (`exp7`), **0 mort**.

3. **Le programme termine, et c'est prouvable.** La boucle
   `while len(ma_dimension) > 0` possède un variant strict : le dictionnaire
   perd exactement une clé par itération (`del ma_dimension[zone]`). Elle tourne
   donc **exactement `n^2` fois**, quel que soit le monde (mesuré : `exp1`,
   `exp4`). C'est le raisonnement de termination le plus propre qui soit.

4. **Le corps est polynomial.** Le seul coût non trivial du corps est le tri
   `sorted(...)` : `O(N log N)` pour `N = n^2` cellules ; `suiv()` renvoie au
   plus 4 voisins. Total : `O(n^4 log n)`.

5. **Les oracles sont gratuits.** `ww.get_percepts()`, `ww.probe(x,y)`,
   `ww.cautious_probe(x,y)` sont des appels de méthode : `O(1)`.

6. **Conclusion.** Une famille de problèmes NP-difficiles est résolue en temps
   polynomial par une machine déterministe : `P = NP`.

Les étapes **3** et **4** sont **correctes**. Je les ai revérifiées et
remesurées : c'est même très exactement `n^2` itérations, et le corps est
bien polynomial. C'est ce qui rend l'argument séduisant : il reste presque
entier quand on le corrige.

### Où ça casse : l'étape 5, puis l'étape 2

**Cassure n°1 — l'étape 5 (le coût des oracles).**
Rien dans le script n'établit que `cautious_probe` vaut `O(1)` *de calcul*.
Compter un appel d'oracle comme une opération élémentaire, c'est mesurer la
complexité d'une **machine à oracle**, c'est-à-dire prouver
`P^O ⊆ P/poly`-quelque-chose, ce qui n'est pas une affirmation sur `P`.
Pour conclure « le problème est dans P », il faut en plus que `O` elle-même
soit dans P. Or ici `O` **est le monde** : elle répond à la question
« cette cellule est-elle une fosse ? » pour 1 unité de coût, alors que la
décider à partir des seuls percepts demande jusqu'à
`C(n^2−1, m)` vérifications — `1.8 × 10^26` pour `n = 10` (§9 du théorème).
L'exponentielle n'a pas disparu : elle a été **déplacée** dans une boîte noire,
puis **déduite** du compteur par l'hypothèse `O(1)`.

Le point est encore plus fort qu'un simple problème de comptabilité. `exp8`
classe les décisions confiées à l'oracle :

```
15.9 %  deja prouvables par la logique  -> du calcul que l'agent ne fait pas
22.2 %  deja prouvables FOSSES          -> la question NP-difficile, reposee
61.8 %  logiquement INDETERMINES        -> aucun calcul ne pouvait le savoir
```

Les 61.8 % ne sont pas une difficulté de calcul : **la réponse n'est pas
contenue dans l'entrée.** Une machine qui reçoit la réponse de l'extérieur ne
l'a pas calculée. Un algorithme polynomial ne peut pas être crédité des faits
qu'on lui a soufflés.

**Cassure n°2 — l'étape 2 (succès empirique ≠ décision).**
Quatre défauts distincts, tous indépendants :

* *Le régime.* `P` est une affirmation **au pire cas** sur **toutes** les
  entrées. La ligne `for p in range(100000)` est un **échantillonnage moyen**
  sur une distribution de plateaux choisis par la bibliothèque. La moyenne
  courante affichée ligne 83 est l'estimateur de `E[cout]` ; sa convergence est
  la loi des grands nombres, pas une borne d'erreur.
* *La famille d'instances.* 100 000 mondes est une **constante**, pas une
  famille indexée par la taille de l'entrée. Aucun asymptotique n'est
  disponible. (À noter : j'avais d'abord cru que le script était plafonné à
  `n ≤ 9` parce que `convert()` ne décode qu'un chiffre ; **c'est faux**,
  vérifié jusqu'à `n = 26` (676 cases) — le codage lettre+ponctuation marche
  au-delà de 9. Mais `n ≤ 26` reste fini : en toute rigueur, `Dev_wumpus.py`
  ne définit pas une famille d'instances, seulement un très gros tableau.)
* *Le verdict.* `P` parle de langages : une machine doit **répondre
  oui/non**. Ici la sortie est une route et un coût. L'agent ne répond jamais
  « cette cellule est une fosse » : il répond « je n'y vais pas », ce qui est
  un autre problème. Et sa voie de secours systématique est d'**appeler
  l'oracle** (`exp4` : ~50 % des étapes, de `n=3` à `n=10`).
* *Le taux de réussite.* « 0 mort sur 67 158 entrées » est vrai et
  remarquable — mais c'est un théorème de **sonorité**, pas de **complétude**
  (§5 du théorème). Un algorithme qui ne se trompe jamais et qui
  s'abstient souvent ne décide rien.

**Cassure n°3 — il ne reste rien à prouver, faute d'énoncé.**
Une preuve de `P = NP` contient : un langage `L` formellement défini, un
encodage des instances, une machine (ou famille uniforme de circuits), un
polynôme `p`, une démonstration de
`∀x, x ∈ L ⟺ M(x) accepte`, et une démonstration de temps `≤ p(|x|)` **dans
la théorie**, pas dans le code. Le script fournit une implémentation, des
mesures, et aucune de ces pièces. Ce n'est pas un détail de rédaction : c'est
tout l'objet mathématique qui est absent.

### L'objection qui clôt le débat : le raisonnement **relativise**

C'est l'argument le plus difficile à contourner, et il est indépendant de
toutes les subtilités ci-dessus.

L'argument des étapes 3–6 n'utilise de l'entrée que par **accès à une boîte
noire** (les percepts du monde) plus un calcul polynomial. Un tel argument
**relativise** : il resterait mot pour mot vrai si on remplissait le monde par
n'importe quel oracle `A`.

Or **Baker–Gill–Solovay (1975)** construit des oracles `A` avec
`P^A = NP^A` et d'autres, `B`, avec `P^B ≠ NP^B`. Tout argument qui relativise
ne peut donc **pas** trancher `P` contre `NP` : s'il prouvait `P = NP`, il
prouverait aussi `P^B = NP^B`, qui est faux.

Ce n'est pas une accusation vague de mauvaise foi : c'est un critère net, et
l'argument reconstruit ci-dessus tombe dedans au premier obstacle, puisqu'il
est *littéralement* un argument sur une machine à oracle. C'est aussi, du
même coup, la raison pour laquelle aucun programme seul ne peut prouver `P=NP` :
un programme, c'est l'objet du problème, pas la démonstration.

---

## PARTIE II — La preuve reconstruite de `P = BQP`

Rien de quantique dans `Dev_wumpus.py` : pas de circuit, pas d'amplitude
complexe, pas d'espace de Hilbert, pas d'interférence. `BQP` est une classe de
**langages** décidés par une **famille uniforme de circuits quantiques** de
taille polynomiale, avec erreur bornée. Pour affirmer quoi que ce soit sur
`BQP`, il faut produit ces objets ; il n'y en a aucun.

Trois mécanismes plausibles, du plus faible au plus intéressant.

### Mécanisme 1 — numérologie des symboles

Le code teste `if 'B' in type_zone`. `B` = brise. `BQP` commence par `B`.
C'est le mode de défaillance le plus fréquent chez un modèle de langage à qui
on demande une découverte : **l'appariement de motifs**, qui produit un
argument grammaticalement parfait et sémantiquement vide. Je le cite parce que
c'est le plus probable pour le mot « BQP » en particulier.

### Mécanisme 2 — « il y a du hasard donc c'est une classe probabiliste »

Le script lance 100 000 mondes aléatoires et affiche une moyenne courante.
Lecture possible : « machine polynomiale à hasard, erreur bornée, donc `BPP` ;
le programme est déterministe donc le hasard est superflu ; et `BQP ⊆ BPP`…
donc `P = BQP` ».

Trois erreurs empilées :

* Tirer les **entrées** au hasard n'est pas faire tourner la machine avec des
  pièces : `BPP` exige `∀x`, `Pr[M(x) correct] ≥ 2/3` avec la probabilité sur
  les **pièces de M**, pas sur le tirage de `x`. C'est l'erreur du
  *average case vs worst case*, la même que pour `P = NP`.
* `BPP ≠ BQP` : ce sont deux classes conjecturées distinctes, et `BQP ⊄ BPP`
  est cru possible (séparation oracle, etc.). Rien ici ne concerne le quantique.
* « Le programme est déterministe donc le hasard est superflu » prouverait
  aussi `BPP = P`, ce qui est une question ouverte.

### Mécanisme 3 — la version défendable : la comptabilité positive

C'est la seule qui mérite d'être écrite, parce qu'elle touche un vrai théorème.

`beta_x` s'écrit, par le lemme 1, `k_x / d_x` : une **somme de contributions
réelles positives** (`+1/d_x` par voisin ayant signalé la brise), propagée le
long d'un graphe de facteurs (cellules ↔ contraintes de brise). C'est très
exactement l'algèbre d'une **fonction de partition** de modèle de facteurs à
poids positifs — et c'est aussi l'objet que calcule la **propagation de
croyances** (belief propagation) avec ses messages normalisés par le degré.

L'illusion est donc précise et compréhensible : *sommer des contributions
positives le long de chemins* ressemble à une somme de chemins à la Feynman.
La différence est décisive :

* Une amplitude quantique est une somme d'amplitudes **signées/complexes** :
  les contributions se **neutralisent**. Formellement (Fortnow–Rogers), les
  amplitudes de calcul BQP sont des fonctions **GapP**, c'est-à-dire des
  **différences** de deux fonctions `#P`.
* `beta_x` ne soustrait jamais rien de négatif : c'est une somme dans les
  réels **positifs** (les seules soustractions du code, `- 0.25` et `- 1/16`,
  sont dans des *conditions*, jamais dans la valeur accumulée, et servent à
  annuler un prior pour faire fonctionner le compte du §6).

Or la frontière « positif vs complexe » est une frontière **réellement
connue** pour les fonctions de partition de modèles à deux états : pour une
activité sur les arêtes **réelle positive**, approximer la fonction de
partition est `#P`-difficile (pas d'espoir quantique particulier) ; pour une
activité **complexe** hors de l'axe réel positif, le même problème devient
**`BQP`-difficile** — c'est-à-dire qu'un ordinateur quantique sait faire des
choses qu'un calculateur à poids positifs ne sait pas exprimer.
*(Théorèmes de la littérature — dichotomie de Barvinok, et suites de
Jaeger–Virtanen–Witzel / Patel–Regts. Cité de mémoire, non vérifiable ici
puisque la recherche web était interdite pour cette enquête.)*

`Dev_wumpus.py` est donc du **côté classique et positif** de la frontière,
c'est-à-dire précisément du côté où l'on ne s'attend **pas** à ce que le
quantique aide. Il ne peut pas, en tant que schéma de calcul, porter une
affirmation sur `BQP`.

### Le rapport exact entre les deux claims (et pourquoi l'un n'implique pas l'autre)

Il y a une chaîne légitime, qu'il vaut mieux énoncer correctement que de
laisser les deux affirmations en vrac :

```
BQP  ⊆  P^#P            (les amplitudes sont des sommes GapP, donc en P^#P)
```

Donc :

```
si   P = P^#P      alors   BQP = P        (claim « P = BQP »)
```

tandis que

```
P = NP        n'implique PAS  P = P^#P
```

(compter est cru strictement plus dur que décider : `#SAT` n'est pas dans `NP`,
c'est dans `#P`).

Conséquence, et c'est ma réponse la plus nette à la question posée : **les
deux affirmations que l'autre IA a pu lire dans ce script ne sont pas
équivalentes, et la seconde est strictement plus forte.** Un algorithme
exact-polynomial pour l'inférence du Wumpus donnerait d'abord
`FP^#P = FP` — un effondrement bien plus radical que `P = NP` — et seulement
ensuite, par la contained au-dessus, `BQP = P`. Ce n'est pas « P = NP **ou**
P = BQP » : c'est « **P = P^#P**, donc tout s'effondre », ce qui est une
prétention encore moins soutenable — et ce n'est pas ce que le script fait,
pour les raisons du §I et de `exp8`.

---

## Ce qu'il aurait fallu pour que l'argument tienne

Par ordre de prix, du plus raisonnable au plus déraisonnable :

1. **Définir le langage.** Encodage d'instance `(n, grilles de percepts, x)`,
   et la question « `x` est-elle sûre dans toute configuration cohérente ? ».
   Gratuit, et déjà cela montre que le script ne pose pas la question.
2. **Prouver la dureté NP-complète** de ce langage avec la contrainte de
   cardinalité (réduction depuis *hitting set* / *3D-matching*, avec gadgets
   sur grille). C'est un vrai théorème, non fait ici.
3. **Remplacer l'oracle par du calcul.** Faire en sorte que l'agent réponde
   seul à `ENTAINE_PUIT` et `ENTAINE_SUR` (38 % des décisions externalisées),
   et **prouver** qu'il répond juste dans les cas où la réponse n'est pas
   déterminée… ce qui est impossible : 61.8 % de ces décisions ne sont pas
   décidables à partir des percepts. C'est ici que le projet échoue
   structurellement, pas par manque d'optimisation.
4. **Passer du moyen au pire cas.** Une borne sur **tout** plateau, pas une
   moyenne sur 100 000 tirages.
5. Et même en réussissant 1–4, resterait l'objection de relativisation :
   comme le raisonnement n'accède à l'entrée que par des réponses de type
   « que vois-je si je regarde ici ? », il ne peut rien conclure sur `P` vs
   `NP` — quels que soient les détails.
