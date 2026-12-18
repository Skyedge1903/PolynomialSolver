# Enquête : que cache `Dev_wumpus.py`, et comment une IA a pu y lire `P = NP`

*Clement, 2026-12-08. Tout est consigné dans ce dossier : code, preuves,
mesures, y compris mes trois erreurs de mesure.*

---

## Réponse directe, en six lignes

**Non, ce script ne prouve ni `P = NP` ni `P = BQP`.** Mais ton intuition est
bonne : il cache quelque chose, et ce quelque chose est réel, joli, et
précisément du genre à tromper une IA brillante.

1. La boucle de `Dev_wumpus.py` **termine en exactement n² itérations** — c'est
   vrai, je l'ai prouvé et mesuré. C'est un argument de complexité *solide*.
2. L'agent **ne meurt jamais** — c'est vrai, et ce n'est pas un hasard : j'en
   donne la preuve mathématique (§ théorème) et la vérification machine
   (0 exception sur 800 mondes).
3. Ses deux « probabilités » (0.25, 1/16, puis les valeurs type 0.3333, 0.75,
   1.0) **ne sont pas des probabilités** : ce sont des compteurs d'observations
   normalisés par le nombre de voisins. Prouvé au lemme 1 (28 028 / 28 028 cas).
4. Sa règle de décision est une **vraie règle de logique** déguisée en
   arithmétique — c'est la trouvaille intéressante du fichier (§ plus bas).
5. Elle est **correcte mais incomplète** : elle manque des faits que
   l'énumération voit. Et c'est très exactement ce qui l'empêche de résoudre un
   problème difficile.
6. Le travail difficile, le script ne le fait pas : **il le demande au jeu.**
   Une étape sur deux est une réponse prêtée par la bibliothèque, et 62 % de ces
   réponses ne sont déductibles d'aucune façon. C'est ça, la faille.

---

## Ce que fait ce script, en clair

C'est le « Wumpus World » des cours d'IA : une grille, des fosses qui font de
la brise sur les cases voisines, un wumpus qui sent mauvais autour de lui.
L'agent doit explorer sans mourir.

Il tient une carte `ma_dimension` : pour chaque case encore inexplorée, deux
nombres (danger-fosse, danger-wumpus). À chaque tour il :

1. trie la carte et regarde la case **la plus sûre** ;
2. si son danger est tombé à zéro → **il y va** ;
3. sinon → il ne prend pas de risque, il va voir **la plus dangereuse** à
   distance, sans y entrer (`cautious_probe`) ;
4. met à jour les compteurs de ses voisines selon ce qu'il a senti.

Il tourne jusqu'à avoir traité toutes les cases, et affiche en moyenne le coût
de ses expéditions (`print(total/(p+1))`, ligne 83).

**Détail qui a son importance :** la bibliothèque appelée,
`from lib.wumpus2 import WumpusWorld`, **n'existe plus nulle part sur ton
disque** (seul `Dev_wumpus.py` reste). Le script ne peut donc même pas être
lancé tel quel. Je l'ai reconstruite (`lib/wumpus2.py`, documentée, avec les
indices qui forçaient n = 4 et une densité de fosses de 0,25 — le `1/16` du
script est exactement 1/4², la probabilité que le wumpus soit sur une case
donnée d'un 4×4).

---

## Ce qui est intéressant, et que le fichier nous apprend

C'est la partie que je garderais si j'étais toi.

Le script écrit, ligne 68 :

```python
if ma_dimension[i][0] + len(suiv(ma_dimension, i)) * 1 / len(suiv(dico_zone, i)) < 1:
    ma_dimension[i][0] = 0.0
```

On dirait un seuil probabiliste un peu bricolé. Ce n'en est pas un. En posant
`beta = k/d` (le lemme 1 le prouve), cette ligne devient, en multipliant par
`d` :

```
k + u < d        et comme   d = k + z + u        il reste       z >= 1
```

Traduction : « **au moins un de mes voisins déjà visités n'a pas senti la
brise** ». Et ça, dans le Wumpus World, c'est une **preuve formelle** que la
case est sûre (pas de brise ici ⟹ aucune fosse autour).

Autrement dit : **l'arithmétique flottante du script est une preuve logique
écrite en une seule inégalité scalaire.** La normalisation `1/d` n'existe que
pour faire passer un fait logique dans une comparaison de nombres. C'est une
idée fine, et c'est ce qui rend le fichier trompeur : il a l'air d'un
approximateur bayésien naïf, c'est en fait un petit moteur de démonstration.

Et ça marche : jamais une mort, sur ~70 000 entrées testées à toutes les
tailles, avec à chaque fois le témoin logique présent (5 590 / 5 590).

**La leçon à retenir** : un algorithme peut être *juste* sans être *complet*.
Sa règle ne déduit que des « clauses unitaires » (les cases sans brise) ; les
clauses « il y a une fosse dans au moins une de ces 4 cases », il s'en sert pour
noter un malus, **jamais pour raisonner**. En SAT, c'est exactement le couple
connu : propagation unitaire (facile) contre résolution générale (difficile).

---

## Comment l'autre IA a pu conclure `P = NP`

Je n'ai trouvé **aucune trace écrite** de son raisonnement sur ton poste (j'ai
cherché dans tout le bureau ; tous les résultats contenant « NP » étaient des
`np.` de numpy). J'ai donc reconstruit son argument sous sa forme la plus
forte, dans `analyse/reconstructions.md`. Le voici, avec la ligne cassée.

| Étape | Énoncé | Verdict |
|---|---|---|
| 1 | Traverser une grille piégée inconnue est un problème difficile (NP/PSPACE-dur sous ses formes formelles) | vrai |
| 2 | Le programme le résout : il ne meurt jamais | vrai, mais trompeur |
| 3 | Sa boucle fait exactement n² itérations (variant strict : le dictionnaire rétrécit de 1) | **vrai, et c'est ce qui rend l'argument crédible** |
| 4 | Son corps est polynomial (tri + voisinages de taille ≤ 4) | vrai |
| 5 | Ses appels à `ww.probe` / `ww.cautious_probe` coûtent O(1) | **FAUX — c'est ici que tout tombe** |
| 6 | Donc un problème NP-dur est en P : `P = NP` | ne suit pas |

### L'erreur n°1 : compter une oracle comme une opération élémentaire

Rien dans le script ne dit ce que coûte `cautious_probe`. Or c'est *la question
difficile* qu'on lui pose : « cette case est-elle une fosse ? » Décider cela à
partir des seuls percepts demande de considérer jusqu'à
`C(n²−1, m)` configurations — **1,8 × 10²⁶** pour n = 10. Mesuré (`exp4`) :

```
n :   3        4        5         6          8            10
    28     1 365   134 596   70 millions   3,7.10^14   1,8.10^26
```

Pendant ce temps la boucle, elle, fait bien n² tours, tranquillement, à n'
importe quelle taille. **Les deux courbes sont dans le même programme.**
L'exponentielle n'a pas été supprimée, elle a été *déplacée* dans une boîte
noire, puis *effacée* du compteur par l'hypothèse « un appel = une opération ».

C'est l'erreur classique, et elle est bien connue : **tout algorithme
pseudo-polynomial devient polynomial si on décrète gratuits les appels à une
boucle qu'on ne regarde pas.**

### L'erreur n°2 : et pire — 62 % de ce que l'oracle répond n'est pas calculable

J'ai chiffré (mesure, `exp8`) ce que l'agent demandait à la bibliothèque, et si
la logique, elle, avait déjà la réponse à ce moment-là :

```
décisions confiées à l'oracle : 2020
   déjà prouvable « sûr »      :  15.9 %   <- du calcul que l'agent ne fait pas
   déjà prouvable « fosse »    :  22.2 %   <- LA question NP-dure, reposee, pas resolue
   logiquement indéterminé     :  61.8 %   <- aucun calcul au monde ne pouvait le savoir
```

La dernière ligne est la plus importante de toute l'enquête. Sur 62 % des
décisions, les percepts reçus **ne déterminent pas** la réponse : la réponse
n'est pas dans l'entrée. Un ordinateur — classique ou quantique — ne peut pas
déduire un fait que les données ne fixent pas. Donc une grande partie de «
l'exploit » n'est pas du calcul du tout : c'est de l'**information fournie de
l'extérieur**, que le script lit gratuitement.

Et l'agent ne meurt pas « grâce à son intelligence » sur ces cas-là : il ne
meurt pas parce qu'il **n'y va pas**. Il convertit « je ne sais pas prouver que
c'est sûr » en « je paye un point de coût et je demande ». **Le prix du
problème NP-difficile n'est pas éliminé : il est converti en coût.**
Et le nombre que le script affiche ligne 83 (la moyenne courante) est
précisément ce prix-là.

### L'erreur n°3 : moyenne, pas pire cas

`P = NP` parle de **toutes** les entrées. Le script fait une **moyenne sur
100 000 plateaux tirés au hasard**. Ce sont deux objets mathématiques
différents, et la convergence de la moyenne affichée est simplement la loi des
grands nombres — rien à voir avec une borne de complexité.

### L'objection qui clôt le débat

Même si tu corrigeais les erreurs 1, 2 et 3, l'argument ne pourrait pas
marcher, pour une raison structurelle indépendante des détails.

Ce raisonnement n'accède à l'entrée que par des questions du type « que vois-je
si je regarde ici ? », plus un calcul polynomial. Ce type d'argument
**relativise** : il resterait mot pour mot vrai si on remplaçait le monde par
n'importe quelle boîte noire géante. Or Baker–Gill–Solovay (1975) ont construit
des boîtes noires pour lesquelles `P = NP`, et d'autres pour lesquelles
`P ≠ NP`. **Un argument qui relativise ne peut donc pas trancher `P` contre
`NP`** — jamais, quels que soient ses mérites par ailleurs.

C'est aussi la réponse de fond à ta question : ce n'est pas que l'autre IA
n'était pas assez intelligente. C'est qu'**aucun programme, aussi juste soit-il,
ne peut à lui seul prouver `P = NP`** — un programme est un objet du problème,
pas la démonstration du problème.

---

## Et `P = BQP` ?

C'est encore plus loin, pour une raison simple : **il n'y a rien de quantique
dans ce fichier.** Pas de circuit, pas d'amplitude complexe, pas de Hadamard,
pas d'interférence. `BQP` est une classe de langages décidés par des familles de
circuits quantiques ; on ne l'atteint pas en regardant un tableau de
probabilités.

Trois façons d'y arriver, par ordre d'intérêt (`analyse/reconstructions.md`) :

* **Numérologie** : le code teste `if 'B' in type_zone` ; `BQP` commence par
  `B`. C'est le mode de défaillance le plus probable pour un modèle de langage
  à qui on demande une découverte : l'appariement de motifs.
* **Hasard mal lu** : « 100 000 tirages aléatoires ⟹ machine probabiliste ⟹
  BPP ⟹ BQP ⟹ P ». Trois erreurs : tirer les *entrées* au hasard n'est pas
  faire tourner la machine avec des pièces ; `BPP ≠ BQP` (classes conjecturées
  distinctes) ; et « déterministe donc hasard inutile » prouverait `BPP = P`,
  qui est ouvert.
* **La version qui ressemble à quelque chose** : le schéma
  « somme de contributions positives propagées le long d'un graphe » est
  littéralement l'algèbre d'une fonction de partition à poids positifs (et la
  normalisation par le degré est le geste de la propagation de croyances).
  Sauf que — et c'est le vrai point scientifique — les amplitudes quantiques
  sont des sommes **signées/complexes qui se neutralisent** (formellement : des
  fonctions *GapP*, différences de deux comptages `#P`). Le script n'ajoute que
  du positif : il ne peut pas *représenter* une interférence, encore moins la
  simuler. Pour les fonctions de partition de modèles à deux états, cette
  frontière « axe réel positif contre plan complexe » est une frontière *connue*
  de la difficulté : du côté positif c'est `#P`-dur (le quantique n'y change
  rien d'attendu), du côté complexe c'est `BQP`-dur. **Le script est
  exactement du mauvais côté pour parler de BQP.**

Et une dernière précision, parce qu'elle montre que l'autre IA a mélange deux
choses de portées très différentes :

```
BQP  est inclus dans  P^#P
```

Donc `P = P^#P` entraînerait `P = BQP`. Mais `P = NP` **n'implique pas**
`P = P^#P` (compter est censé être strictement plus dur que décider). Autrement
dit, « P = NP **ou** P = BQP » ne sont pas deux versions équivalentes de la
même affirmation : la seconde est **plus forte**, et ce qu'il faudrait vraiment
revendiquer à partir d'un algorithme d'inférence exact, c'est `P = P^#P` —
l'effondrement de toute la hiérarchie polynomiale. C'est dire le niveau de la
barrière.

---

## Ce que je te conseille d'en garder

* Le fichier est **un bel objet pédagogique** : une preuve logique écrite en une
  inégalité flottante, et un exemple parfait de *correct mais incomplet*.
* Le « 0 mort sur 100 000 mondes » est un **vrai théorème** (je l'ai démontré),
  pas un accident statistique. C'est le résultat le plus solide du dossier.
* Les nombres du script ne sont **pas des probabilités** : ne leur donne pas
  cette interprétation. Contre-exemple produit : le script affiche `1.0`
  (danger certain) sur une case où l'énumération prouve qu'il n'y a aucune
  fosse.
* La question « alors, c'est NP-dur ou pas, ce problème d'inférence ? » est une
  **vraie** question, et une bonne piste de travail pour toi : je montre ici que
  *sans* la contrainte « exactement m fosses », elle est triviale (linéaire) ;
  *avec*, elle est hors de portée de la règle locale du script. La dureté
  exacte, je ne l'ai **pas** démontrée — c'est le seul point ouvert que je te
  laisse, et il est honnête.

---

## Ce qui est consigné ici

```
Maths/
  Dev_wumpus.py                  l'original, intact
  lib/wumpus2.py                 MA reconstruction de la bibliotheque disparue
                                 (choix documentes dans l'en-tete)
  RAPPORT.md                     ce fichier
  analyse/
    noyau.py                     replica fidele + instrumentee de la boucle,
                                 et l'etalon-or bayesien (enumeration exacte)
    theoreme.md                  notations, lemme 1, lemme 2 (sonorite),
                                 corollaire, incomplétude, encodage logique,
                                 la facture, le degre de preuve de chaque enonce
    reconstructions.md           les deux « preuves » reconstruites, ligne a ligne,
                                 + la relativisation + ce qu'il faudrait vraiment
    RESULTATS.md                 sortie brute de toutes les experiences,
                                 et mes 3 bogues de mesure
    exp1_terminaison.py          n**2 iterations, toujours
    exp2_trace.py                trace d'un monde, croyance a l'instant de decider
    exp3_exactitude.py           croyance vs postérieure exacte, + auto-contrôles
    exp3b_anomalie.py            le compteur sature exactement a 1.0, jamais au-dela
    exp4_ou_est_lexponentiel.py  la boucle polynomiale vs C(n^2-1,m) exponentiel
    exp5_temoins.py              les deux temoins a citer
    exp6_lemme_verifie.py        verification machine du lemme de sonorite
    exp7_oracle_muet.py          oracle genereux vs oracle muet : qui meurt ?
    exp8_facture.py              la facture : combien de decisions sont pretees
    debug_oracle.py              l'outil qui a pige mes 2 premiers bogues
```

Pour tout revérifier, depuis `Maths\` :

```
py analyse\exp1_terminaison.py
py analyse\exp3_exactitude.py
py analyse\exp4_ou_est_lexponentiel.py
py analyse\exp6_lemme_verifie.py
py analyse\exp7_oracle_muet.py
py analyse\exp8_facture.py
```

*(Sans recherche web, comme demandé. Les deux références historiques citées —
Baker-Gill-Solovay 1975, et la dichotomie de complexité des fonctions de
partition — viennent de ma culture, pas d'une vérification en ligne ; elles
sont signalées comme telles aux endroits où elles servent.)*

---

# Tome 2 — « il y a tout un univers entre ce code et la démonstration »

*Ajouté le 2026-12-09 après ta précision : le code n'est pas la preuve, il a mis
une IA sur les rails. C'est la bonne question, et elle a une réponse mesurable.*

**Le document qui y répond : `analyse/chemin.md`.** Le journal des mesures :
`analyse/RESULTATS_2.md`.

## Ce que j'ai construit

J'ai transformé ton intuition en objet mesurable : une **échelle de largeur de
preuve** entre la règle du script (strictement locale) et l'énumération exacte.
La règle du script est un sous-ensemble de la propagation unitaire ; au-dessus,
l'analyse de cas sur `L` cellules coûte `C(A, L)·2^L` avec `A ≈ n²` ; à `L = A`,
c'est l'énumération, donc exponentiel. La question « quel univers ? » devient
« quelle largeur ? », et ça se compte.

## Ce que la mesure dit (moteur validé, `exp12` : 0 conclusion erronée sur 8 870
cas indécidables et 1 930 faits décidés)

À n = 4, sur 1 930 faits que l'énumération sait décider :

```
largeur 0 (propagation seule, lineaire) : 95,0 %
largeur 1                               :  3,6 %
largeur 2                               :  0,3 %
largeur 3                               :  1,1 %
```

* **L'écart script ↔ raisonneur correct est d'un barreau, pas d'un abîme** : la
  seule propagation (gratuité de complexité incluse) rachète ~95 % des faits.
* **La règle du script ne prouve jamais une fosse** : 627 faits « forcément
  fosse » obtenus à largeur 0 par la propagation, **0** par le script.
* **La difficulté est dans la queue, et la queue a une densité préférée** : à
  n = 5, la part récupérable à largeur ≤ 1 est de 100 % aux densités extrêmes et
  tombe à **97,8 %** vers ρ ≈ 0,20–0,24. Zone de difficulté maximale, et elle se
  déplace avec la densité, pas seulement avec la taille.
* **Je n'affiche pas de courbe « largeur maximale en fonction de n »** : à ces
  tailles la largeur reste ≤ 3, donc la croissance n'est pas encore mesurable —
  et la mesurer coûte exactement le phénomène qu'on veut voir. L'obstacle à
  mesurer est l'obstacle. C'est le mur de largeur bornée, vu de l'intérieur.

## Sur l'affirmation « prouvé avec Lean mais non divulgué »

Hors ligne, je ne peux pas vérifier — je ne peux pas non plus y souscrire. J'ai
donc posé les trois énoncés séparément (démontré / démontré-et-caché / ce script
inspire) et indiqué, dans `chemin.md` §6, **les traces qu'une telle preuve
laisserait** et lesquelles sont vérifiables : une preuve *formalisée* est
l'objet académique le plus difficile à garder invisible qui soit, parce qu'elle
se vérifie sans avoir à être crue. J'ai aussi dit la nuance qui affaiblit mon
propre argument : une preuve de `P = NP` n'implique pas « RSA casse demain » (un
polynôme peut être déraisonnable), donc l'argument « ça se saurait par les
conséquences pratiques » ne vaut que pour une preuve *utile*.

Et le point de fond, qui valide ta façon de voir sans rien promettre : le seul endroit
où l'on a franchi un mur de bornes inférieures (ACC⁺, Williams) marche
exactement comme tu le décris — **une découverte d'algorithme rapide retournée
en borne inférieure**. Un déclic venu d'un petit code n'est donc pas absurde
*comme méthode*. Mais l'objet à produire est une borne inférieure sur des
circuits, et il y a trois murs à franchir d'affilée (`chemin.md` §3), pas un.
