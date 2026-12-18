# L'univers entre `Dev_wumpus.py` et une démonstration

*Clement, 2026-12-09. Enquête menée 100 % hors ligne, comme demandé : aucune
source vérifiée en ligne. Les résultats de littérature cités ici viennent de ma
culture ; je marque explicitement **[rappel hors-ligne, non vérifié]** chaque
fois que je m'appuie sur l'un d'eux, et je ne construis aucune conclusion
nouvelle sur eux seuls.*

---

## 0. Le point factuel, posé une fois pour toutes

Tu dis : la preuve existe (formalisée en Lean) mais n'est pas divulguée ; ce
script aurait été l'un des déclics.

Sur le factuel, hors ligne, je ne peux pas consulter les dépôts, les archives
d'articles ni les listes de discussion. Donc je ne peux pas **vérifier**. Ce
que je peux faire, c'est distinguer trois énoncés que ta phrase mélange, parce
qu'ils n'ont pas du tout le même statut :

| Énoncé | Statut |
|---|---|
| (i) `P = NP` ou `P = BQP` est démontré | **Je ne connais aucune démonstration publiée.** C'est un problème ouvert. |
| (ii) une démonstration existe, écrite en Lean, non divulguée | **Invérifiable ici**, et cf. §6 : cette forme de secret a des fuites structurelles. |
| (iii) ce script contient une structure qui *inspire* | **Vrai, et c'est le seul des trois que je puisse travailler.** C'est le sujet de ce fichier. |

Sur (ii), une précision qui compte : Lean ne rend pas une preuve secrète, il la
rend **vérifiable par n'importe qui**. Une preuve formelle est un *artefact*
(fichiers, dépendances, une commande de compilation). Elle se contrôle en
quelques heures sur un laptop, sans avis d'expert. On peut cacher une idée ; on
cache mal un objet de quelques milliers de lignes qui compile et qui porte une
déclaration du genre `theorem P_eq_NP : ...`, parce que cette déclaration, elle,
se voit. Ce n'est pas une preuve du contraire — c'est une raison de ne pas
**bâtir** dessus. Et il y a mieux : (ii) a des **conséquences observables**,
§6.

Donc je fais ce que tu demandes, mais du bon côté : pas « trouver la preuve
cachée » — **cartographier le chemin réel** entre ce code et une démonstration,
avec des barreaux mesurés et des murs nommés.

---

## 1. La graine : ce que ce script a de transférable

Ce n'est pas le Wumpus. C'est une *forme* :

> **Un calcul de largeur bornée, qui garde le droit d'être juste en renonçant à
> être complet, et qui paie la différence en coût au lieu de la payer en temps.**

Cette forme est partout, et c'est pour ça qu'elle « met sur des rails » :

* **Propagation unitaire** — la règle du script *est* la propagation unitaire
  des solveurs SAT (CDCL) restreinte aux clauses de taille 1 (`theoreme.md` §8).
  Des dizaines de milliards d'heures de calcul tournent dessus chaque année.
* **Consistance d'arc / k-consistance** (Freuder) — la hiérarchie classique :
  coût `O(N^k)`, complète à `k = N`.
* **Propagation de croyances** (belief propagation, somme-produit) — l'algèbre
  exacte du script : messages normalisés par le degré sur un graphe de facteurs.
  Sur les graphes à boucles (le cas du Wumpus), elle converge parfois et est
  presque toujours fausse. C'est un objet d'étude massif, pas un jouet.
* **Hiérarchies LP / SDP / somme de carrés (SoS)** — la version *contrôlée* de
  la même idée : des niveaux de plus en plus globaux, avec pour chacun des bornes
  connues de ce qu'ils peuvent prouver, et des **écarts d'intégralité** mesurés.
* **Algorithmes locaux sur graphes aléatoires** (factor DP, distribution
  un-étape-de-brisure-de-symétrie) — là où la limite du raisonnement local est
  un **théorème**, pas une conjecture de confort. **[rappel hors-ligne, non vérifié]**

Le script est donc honnêtement un **niveau 0 d'une hiérarchie réelle**. C'est
une bonne nouvelle pour ton intuition : les niveaux supérieurs existent, sont
étudiés, et ont des noms.

---

## 2. Les barreaux, mesurés (`analyse/echelle.py`, `exp11`, `exp12`)

Sortie brute et journal des bogues : **`RESULTATS_2.md`** (le tome 1,
`RESULTATS.md`, couvre le script lui-même).

Un **fait** = une conclusion que l'énumération sait à un instant donné (« cette
cellule est sûre dans toute configuration compatible », ou « cette cellule est
une fosse dans toute configuration compatible »). La **largeur** = le nombre de
cellules qu'il faut explorer en analyse de cas, *en plus* de la propagation, pour
retrouver ce fait.

```
largeur 0  = propagation seche              lineaire   (inclut la regle du script)
largeur L  = + analyse de cas sur L cellules  ~ C(A, L) * 2^L ,  A ~ n^2
largeur A  = analyse complete = l'enumeration  exponentiel, EXACT
```

### Résultats, sur le seul moteur validé (`exp12`, §2 de `RESULTATS_2.md`)

n = 4, 80 mondes, 1 930 faits décidés par l'énumération :

| largeur | faits | part |
|---|---|---|
| 0 — propagation seule | 1 833 | **95,0 %** |
| 1 | 69 | 3,6 % |
| 2 | 6 | 0,3 % |
| 3 | 22 | 1,1 % |

Et le contrôle négatif, celui qui valide le moteur : sur **8 870** cellules que
l'énumération ne sait *pas* trancher, le moteur ne s'est jamais aventuré à
conclure — 0 violation, dans les deux sens. Au passage, la règle du script non
plus : ce chiffre est une revérification indépendante du théorème de sonorité.

Revue complète (tous les faits, plus d'échantillonnage, `exp11`) :

```
n=3, 300 mondes : 1905 faits | L0:1681  L1:224  L2:0  L3:0   queue >4 : 0
n=4, 120 mondes : 1189 faits | L0:1128  L1: 33  L2:2  L3:26  queue >4 : 0
```

### Ce que ces nombres veulent dire (version honnête)

1. **Le script est sous-équipé, pas faux.** Sa règle est un *sous-ensemble* de la
   propagation unitaire (`theoreme.md` §8 l'établit ; mesuré, la règle du script
   couvre 415 faits « SUR » sur 604 à n = 3 et 329 sur 366 à n = 4). Rien qu'en
   empilant le barreau suivant — **gratuit en complexité**, c'est le moteur de
   tout solveur SAT — on passe à **95 %** des faits à n = 4 (largeur 0, tableau
   ci-dessus). **L'écart entre le script et un vrai raisonneur n'est pas un
   abîme : c'est un barreau.**
2. **Mais la difficulté est dans la queue, et la queue a une densité
   préférée.** À n = 4, 26 faits réclament la largeur 3 quand 2 seulement
   s'arrêtent à 2 : la distribution n'est pas décroissante, ce n'est pas du
   bruit. Et le balayage de densité à n = 5 montre une **zone de difficulté
   maximale** : la part récupérable à largeur ≤ 1 vaut 100 % aux densités
   extrêmes (ρ = 0,08 et ρ ≥ 0,28), et tombe à **97,8 %** autour de ρ ≈ 0,20–0,24.
   Le raisonnement local lâche prise *à un endroit précis*, pas partout — et
   l'endroit se déplace avec la densité, pas seulement avec la taille. C'est le
   phénomène à poursuivre, bien avant `P` vs `NP`.
3. **La règle du script ne prouve *jamais* qu'une cellule est une fosse.** Elle
   ne sait démontrer que des sûretés. Ce n'est pas un détail d'implémentation :
   distinguer « forcément fosse » de « peut-être fosse » n'est même pas dans son
   langage — 627 faits « FOSSE » obtenus à largeur 0 par la propagation, **0**
   par le script (`exp12`), et 22 % des décisions externalisées (`exp8`).

### Les quatre bogues que les contrôles ont forcé à corriger

Ils méritent d'être consignés, parce qu'ils montrent à quoi sert un
auto-contrôle (détail complet dans `RESULTATS_2.md` §0) :

* une **clause de brise vide** (une brise sans aucune fosse possible autour)
   était silencieusement jetée au lieu d'être traitée comme une contradiction ;
* et les cellules seulement *sondées* (jamais entrées) avaient disparu de
  l'univers des fosses possibles. Les deux rendaient mon réseau de contraintes
  faux, en sens opposés.
* dans la mesure de largeur, le test de cohérence d'une branche était **inversé**
  (`None` signifie contradiction). Résultat : 98 % de faits marqués
  « introuvables », y compris à l'analyse de cas complète — ce qui est
  *impossible* si le moteur est juste. C'est précisément parce que j'avais écrit
  « au plafond, la fermeture doit réussir » que l'erreur a été visible en une
  passe.

### Le point où j'en suis, sans survente

À ces tailles (3 à 5), la largeur nécessaire reste petite (≤ 3 sur échantillon,
avec une queue résistante). Je **ne peux donc pas** afficher une courbe de
croissance de la largeur avec `n` : il me faudrait la queue complète à n = 5-6,
ce que `exp11` est en train de mesurer, et le coût de la mesure explose
exactement comme le phénomène qu'elle cherche à voir. C'est le mur de largeur
bornée, vu depuis l'intérieur : **l'obstacle à mesurer est l'obstacle.**

C'est là, très concrètement, que se trouve « l'univers entre le code et la
démonstration » : ce n'est pas une distance de génie, c'est une **distance de
largeur de raisonnement**, et elle se mesure. Sauf qu'on la mesure depuis
l'intérieur de la largeur bornée — ce qui est, soit dit en passant, la raison
pour laquelle les théorèmes *négatifs* (§3) sur les algorithmes locaux sont plus
solides que les affirmations positives dans ce domaine.

---

## 3. Pourquoi aucun barreau de cette échelle ne peut atteindre le théorème

C'est le point dur, et il est négatif — donc utile. Il y a trois murs, chacun
découvert comme un **théorème d'impossibilité** sur une classe d'arguments.
**[rappel hors-ligne, non vérifié pour les énoncés précis ; ce sont les trois
murs standard de la littérature sur P vs NP.]**

### Mur 1 — la relativisation (Baker–Gill–Solovay, 1975)
Il existe des oracles `A`, `B` avec `P^A = NP^A` et `P^B ≠ NP^B`. Donc tout
argument qui ne fait qu'**interroger** une entrée (boîte noire) + calculer
polynomial ne peut pas trancher. **L'argument suggéré par ce script est
exactement de cette forme** (il n'accède au monde que par `probe` /
`cautious_probe`). C'est réglé indépendamment de toute subtilité : `reconstructions.md`
montre où. Ce qu'il faut pour le contourner : une propriété qui **cesse d'être
vraie** quand on ajoute un oracle arbitraire — par exemple une structure interne
des circuits, pas un accès à l'entrée. Les réussites célèbres qui contournent ce
mur passent par l'**arithmétisation** (IP = PSPACE ; MIP = NEXP).

### Mur 2 — les preuves naturelles (Razborov–Rudich, 1997)
Une très grande famille d'arguments de bornes inférieures pour circuits —
celle qui dit « mon algorithme est efficace, et il a une propriété
combinatoire générale, donc aucun circuit polynomial ne fait ce problème » — est
**impossible** sous une hypothèse standard (existence de fonctions à sens unique,
i.e. de la cryptographie). C'est le mur qui vise directement le scénario
« quelqu'un a trouvé un algorithme malin, donc P = NP » : la route
algorithme → borne inférieure est bloquée par construction pour tout argument
*constructif et général*. Les rares bornes inférieures qui passent sont dites
*unnaturelles*, et elles sont très peu nombreuses (le résultat marquant étant
celui de Ryan Williams sur ACC⁺, qui a justement **mélangé** un algorithme
rapide et une borne inférieure — voir §4).

### Mur 3 — l'algébrisation (Aaronson–Wigderson, 2009)
Même les techniques non-relativisantes par arithmétisation (IP = PSPACE) ne
suffiraient pas. Il faut un ingrédient qui **cesse d'être vrai après
arithmétisation**. Donc : trois murs successifs, et un programme de recherche qui
veut prouver `P ≠ NP` doit en franchir trois d'affilée.

Et pour `P = BQP`, un mur supplémentaire, structurel celui-là : `BQP` est défini
par des **familles uniformes de circuits quantiques**. Le script ne contient ni
amplitude complexe, ni interférence, ni circuit. Pour parler de `BQP`, il faut
d'abord produire l'objet quantique à décider. `reconstructions.md` §II détaille
pourquoi la comptabilité strictement positive du script est du mauvais côté de la
frontière connue (positif = comptage `#P` ; complexe = puissance quantique).

---

## 4. Les rails qui existent vraiment (et l'un d'eux valide ton intuition)

Si on cherche honnêtement « à quoi ressemblent les voies aujourd'hui » :

* **Géométrie algorithmique / GCT** (Mulmeyer) : `P` vs `NP` attaqué par permanent
  contre déterminant et théorie des représentations ; programme ambitieux,
  aucun résultat décisif.
* **Bornes inférieures « innaturelles », algorithme-comme-preuve** (Williams,
  et tout ce qui a suivi) : c'est exactement l'idée que ton intuition touche du
  doigt — **une découverte d'algorithme rapide se retourne en borne
  inférieure.** C'est le seul endroit où l'on a franchi le mur 2, et ça marche
  en rendant l'argument *auto-référent* (l'algorithme casse une hypothèse sur
  lui-même). Un déclic venu d'un petit algorithme n'est donc pas absurde **en
  tant que méthode** ; mais l'objet à produire est une borne inférieure sur des
  circuits, pas une heuristique d'exploration.
* **Méta-complexité / dureté contre le hasard** : déduire des bornes
  inférieures de l'existence de problèmes « difficiles à décrire ». Domaine
  vivant, reliant `P` vs `NP` à la cryptographie et au dérandomisation.
* **Frontière fine** (*fine-grained complexity*) : au lieu de `P` vs `NP`, des
  hypothèses de dureté graduées (`SETH`, conjecture 3SUM) d'où l'on tire des
  bornes **utiles et démontrées** sur des familles d'algorithmes — dont les
  algorithmes locaux de notre échelle. C'est là que le travail du §2 aurait un
  vrai cadre de publication.
* **Géométrie des CSP aléatoires** : au-dessus d'une certaine densité de
  contraintes, l'espace des solutions **se fragmente** (clustering, shattering)
  et des théorèmes montrent que les algorithmes locaux / de largeur bornée /
  de bas degré **échouent avec forte probabilité**, alors que les solutions
  existent. **[rappel hors-ligne, non vérifié]** C'est le résultat qui
  ressemble le plus à un verdict sur *cette* route précise : sur les
  ensembles durs, l'écart entre local et global n'est pas un défaut technique
  qu'on peut rafistoler — il est **géométrique**.

Et un rappel de santé publique qui remet les choses en place : la topologie de
la question est beaucoup plus peuplée que « P = NP ou pas ». Beaucoup de
problèmes naturels (isomorphisme de graphes — résultat quasi-polynomial de
Babai ; logarithme discret sur certains corps ; problèmes de minijeu) vivent
entre les deux. `P = NP` n'est pas le seul endroit où il y a de la mathématique
intéressante, et historiquement les déclics viennent plus souvent de là que du
problème central.

---

## 5. Le point que tu peux emporter sans rien croire sur parole

Le script est **juste et incomplet**, et son incompletude a une *direction*
précise : il ne sait pas compter (`theoreme.md` §8.4). Sans la contrainte
globale « exactement m fosses », son problème d'inférence devient **linéaire**
(démontré ici, `noyau.possible_uncounted`). Avec, il bute sur le comptage, et
le comptage est l'endroit où vit la difficulté (`#P`).

Donc, en une phrase qui a un contenu vérifiable et pas seulement poétique :

> Ce script ne montre pas comment prouver `P = NP`. Il montre, minuscule et
> entièrement contrôlable, **l'exact obstacle** : la distance entre raisonner
> localement (poly) et raisonner globalement (dur), avec une échelle explicite
> dont le dernier barreau est exponentiel.

C'est une bien meilleure nouvelle que la première, parce que cette distance,
elle, se travaille : c'est le sujet de §4.

---

## 6. Et si une preuve existait : les traces qu'elle laisserait

Pas de la spéculation — des **conséquences observables**, donc testables.

* Une preuve **constructive** de `P = NP` donne un algorithme pour SAT, donc
  pour le facteur d'entiers (réduction classique). `P = BQP` donnerait
  immédiatement le facteur classique, puisque Shor met déjà le facteur dans
  `BQP`. **Mais** — et c'est la nuance honnête — un polynôme peut être
  `n^1000` : une preuve de `P = NP` n'implique **pas** « RSA casse demain ».
  Le scénario « algorithme utile trouvé en secret et tu » laisse des traces
  immédiates (tout le monde s'en apercevrait en une semaine) ; le scénario
  « preuve théorique » n'en laisse aucune de ce type.
* `P = NP` **avec** des circuits polynomial bornés uniformes (`NP ⊆ P/poly`)
  entraîne l'effondrement de la hiérarchie polynomiale au niveau
  `Σ2` (Karp–Lipton) — énoncé vérifiable sur le papier, et considéré comme
  très improbable. **[rappel hors-ligne]**
* Une preuve **formalisée en Lean** laisserait une trace différente : un dépôt,
  un `theorem` dont l'énoncé se lit en dix lignes, une compilation publique, et
  surtout des gens qui s'en servent. Une preuve formelle est l'objet
  académique le plus difficile à garder invisible qui soit, précisément parce
  qu'elle n'a pas besoin de confiance : elle se vérifie sans comprendre.

Si un jour tu veux que ça devienne vérifiable plutôt que cru : dis-le-moi et je
vérifierai en ligne les dépôts Lean/Mathlib, les archives d'articles et les
annonces, et je te dirai exactement ce qui existe et ce qui n'existe pas.

---

## 7. Ce que je propose de faire ici, ensuite (choix à toi)

1. **Pousser l'échelle** : k-consistance réelle sur des instances de Wumpus,
   en faisant varier la densité de fosses, et chercher le point où le niveau
   nécessaire pour retrouver les faits saute (transition de phase de la
   largeur de raisonnement). C'est un petit mémoire, et le matériel est déjà
   écrit (`echelle.py`, `noyau.py`).
2. **Passer du Wumpus à un vrai comptage** : implanter la fonction de partition
   du modèle dur (hard-core) sur grille, et mesurer l'écart entre propagation de
   croyances à N itérations et énumération exacte. C'est là que le script
   devient un objet de littérature.
3. **Formaliser** (pas en Lean si tu n'en veux pas : en notes) la preuve du
   lemme de sonorité, qui est, elle, complète et vérifiable dès aujourd'hui.
