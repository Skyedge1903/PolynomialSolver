# Théorème de sonorité de `Dev_wumpus.py`

*Note consignée le 2026-12-08. Toute cette note est vérifiable par les
scripts `analyse/exp*.py` exécutés dans ce même dossier.*

---

## 0. Ce qu'on démontre, en une phrase

L'agent de `Dev_wumpus.py` ne calcule **aucune probabilité** : il tient un
**compteur normalisé** dont l'arithmétique disguise très adroitement une
règle d'inférence logique **correcte mais incomplète** — et c'est
précisément cette incomplétude qui lui évite toute difficulté
d'algorithmique.

---

## 1. Cadre

Un plateau est `C = [n] x [n]`. Pour une cellule `c`, on note

```
N(c) = voisins orthogonaux de c          (|N(c)| = d(c) in {2,3,4})
P    = ensemble des fosses, |P| = m      (m = rho * n^2, A1 exclu)
w    = case du wumpus
```

Les percepts, dans le monde de Wumpus classique :

```
B(c) = 1  ssi  N(c) intersect P != vide      ("il y a de la brise ici")
S(c) = 1  ssi  N(c) = {w}  et w vivant       ("ca sent le wumpus ici")
```

Donc, et c'est le coeur de tout :

```
B(c) = 0  =>  aucune fosse dans N(c)          (implication LOGIQUE)
```

L'état de l'agent (`ma_dimension`) est un dictionnaire `D` des cellules
**pas encore traitées**, chacune portant un quadruplet

```
[beta_x, sigma_x, f_beta_x, f_sigma_x]
```

`beta` et `sigma` sont les deux « probabilités », `f_*` sont les drapeaux
`"Original"` / `"Modifie"`. `A1` est initialisée à `(0, 0)`, les autres à
`(0.25, 1/16)` : **le second nombre est exactement 1/4² = 1/n² pour n = 4**,
la probabilité que le wumpus soit là sur un plateau 4x4. C'est ce qui a permis
de reconstituer que la bibliothèque par défaut construisait un plateau `n = 4`.

---

## 2. Notations dynamiques

À un instant donné, pour `x in D` :

```
u_x = | N(x) intersect D |          voisins encore en course
k_x = | {y in N(x) \ D : B(y)=1} |  voisins TRAITES ayant senti la brise
z_x = | {y in N(x) \ D : B(y)=0} |  voisins TRAITES sans brise
```

### Identité fondamentale

Tout voisin de `x` est soit encore dans `D`, soit déjà traité (les cellules ne
sont retirées de `D` que par le `del` qui suit leur traitement, et `x` n'en a
pas encore été retirée). Donc **toujours** :

```
(1)    d_x = k_x + z_x + u_x
```

---

## 3. Lemme 1 — `beta` est un compteur, pas une probabilité

> **Lemme 1.** Si `x` a été marquée au moins une fois et jamais remise à zéro
> depuis, alors `beta_x = k_x / d_x` exactement.

**Preuve.** La seule écriture qui augmente `beta` est la branche `'B'`
(lignes 39–45) : quand une cellule traitée `y` perçoit la brise, on ajoute
`1/|N(i)|` à chaque voisine `i` encore en course. Cette écriture a donc lieu
pour `x` exactement une fois par voisin traité avec `B(y)=1`, chaque fois de
`1/d_x`. D'où `beta_x = k_x/d_x`. La première écriture (`= 1/d_x`) et les
suivantes (`+= 1/d_x`) posent la même valeur. ∎

**Vérification machine** (`exp6`) : **28 028 cas sur 28 028**, à `1e-9` près,
0 exception.

**Remarque importante.** `beta_x` ne dépend que du *voisinage* de `x`, et
`k_x/d_x` vaut 1 dès que tous les voisins de `x` ont signalé la brise. Cette
saturation à 1.0 n'a rien d'une probabilité égale à 1 (voir §7).

---

## 4. Lemme 2 — sonorité (le résultat central)

> **Lemme 2 (sonorité).** À tout instant, si `beta_x = 0` alors `z_x >= 1`.

Autrement dit : *l'agent ne peut écrire « cette cellule est sûre » que s'il a
déjà traité un voisin qui lui a dit « pas de brise ici »* — et ce voisin
constitue une **preuve** de la sûreté de `x`.

**Preuve.** Il n'y a que deux endroits où `beta_x` est mis à 0.

**Site A — lignes 63–66**, le cas `f_beta = "Original"`.
`Original` signifie « jamais marquée par une brise », donc `k_x = 0`.
La valeur de `beta_x` est alors la valeur initiale `0.25`, et la condition de
l'`if` est

```
0.25 - 0.25 + u_x/d_x < 1   <=>   u_x < d_x
```

Par l'identité (1) avec `k_x = 0` : `d_x = z_x + u_x`, donc `u_x < d_x`
équivaut à `z_x >= 1`. ✓

**Site B — lignes 67–70**, le cas `f_beta = "Modifie"`.
*Cas (i)* : `x` n'a jamais été remise à zéro avant. Par le lemme 1,
`beta_x = k_x/d_x`, et la condition devient

```
k_x/d_x + u_x/d_x < 1   <=>   k_x + u_x < d_x   <=>   z_x >= 1
```

où la dernière équivalence est encore l'identité (1). C'est exactement le
compte rendu : `z_x >= 1`. ✓

*Cas (ii)* : `x` a déjà été remise à zéro une fois. Par hypothèse de
récurrence, `z_x >= 1` était déjà vrai à ce moment-là. Or `z_x` ne peut que
croître (une cellule traitée ne redevient jamais « en course », et `B(y)` est
une propriété fixe du monde). Donc `z_x >= 1` encore. ✓

**Initialisation.** Pour `x != A1`, `beta_x = 0.25 != 0` : l'hypothèse est
vide. Pour `A1`, `beta = 0` mais `A1` est sûre par axiome du problème (le
départ est toujours sain). ∎

**Vérification machine** (`exp6`, 800 mondes) :

```
remises a zero de la coordonnee brise : 5358
   dont justifiees par z >= 1         : 5358   (100 %)
exceptions                            : 0
```

### Symétrique pour la puanteur

Le même raisonnement, mot à mot, avec `S` à la place de `B` et le wumpus à la
place des fosses, vaut pour `sigma_x` (prior `1/16`, même normalisation
`1/d_x`), **à une troisième source près** : la branche `'W'` (lignes 54–58) met
`sigma` à 0 **partout** quand le wumpus est tué. C'est également correct : un
wumpus mort ne sent plus nulle part. Machine :

```
remises a zero de la coordonnee puanteur : 9681
   dont justifiees par z >= 1 (sans puanteur)  : 6843
   dont justifiees par wumpus tue ('W')        : 2838
   exceptions                                  : 0
```

---

## 5. Corollaire — l'agent ne meurt jamais (et ce n'est pas un hasard)

> **Corollaire 1.** L'agent n'entre jamais dans une fosse.

**Preuve.** L'agent n'entre (`ww.probe`) que dans la branche où
`beta_x = 0` et `sigma_x = 0` (ligne 30). Par le lemme 2, `z_x >= 1` : il
existe une cellule traitée `y` voisine de `x` avec `B(y) = 0`. Par la sémantique
du monde, `B(y) = 0` signifie qu'il n'y a **aucune** fosse dans `N(y)` ; or
`x in N(y)`. Donc `x` n'est pas une fosse. ∎

Mesuré, sans enumeration : `exp3` donne 0 mort sur 2 581 entrées réelles
(n = 3, 4, 5) et `exp7` 0 mort sur 67 158 entrées (n = 3 à 10). `exp6` confirme
que chaque entrée possède son témoin `z >= 1` : 5 590 / 5 590.

**C'est le seul énoncé de complexité-correctitude que le script établisse
vraiment, et il est vrai.**

---

## 6. D'où vient la règle, et pourquoi elle est belle

L'inégalité

```
beta_x + u_x/d_x < 1
```

n'est pas un seuil probabiliste choisi au hasard. En posant `beta_x = k_x/d_x`,
elle devient, en multipliant par `d_x` :

```
k_x + u_x < d_x        puis, avec d_x = k_x + z_x + u_x,        z_x >= 1
```

C'est-à-dire, écrit en français :

> « le nombre de mes voisins déjà traités dépasse le nombre d'entre eux qui
> ont senti la brise »  ⟺  « au moins un voisin traité n'a **pas** senti la
> brise ».

**La normalisation `1/d_x` sert uniquement à faire rentrer une information
logique dans une comparaison scalaire.** Le `- 0.25` du cas `Original` n'est
pas un retrait de probabilité a priori : c'est le terme qui annule le prior
pour que la même inégalité se réduise au même compte dans le cas `k_x = 0`.

C'est une idée honnête et assez fine. Elle a un défaut de fabrique assumé par
le code : une fois qu'une cellule a été remise à zéro, son drapeau reste
`"Modifie"`, si bien qu'une brise **postérieure** peut la re-marquée et lui
redonner `beta > 0` — l'agent « oublie » une sûreté qu'il avait pourtant
démontrée et repart dans la branche prudente. C'est de l'incomplétude
supplémentaire, jamais de l'unsoundness (lemme 2, cas (ii)).

---

## 7. Ce qui n'est PAS vrai : les nombres ne sont pas des probabilités

Contre-exemple produit par `exp5` (plateau 4x4, graine 3, étape 15) :

```
     1 S  X  W  .
     2 .  .  X  .
     3 .  .  X  .
     4 X  .  .  .          X = fosse, W = wumpus, S = depart
```

L'agent affiche `beta = 1.0000` en `D4` : ses deux voisins ont signalé la
brise, le compteur est saturé. L'énumération exhaustive des configurations
compatibles avec les percepts donne **0 fosse en `D4` sur 10 configurations**.
`D4` n'est même pas une fosse sur le plateau (c'est l'or).

Les deux voisins `C4` et `D3` sentent la brise à cause des fosses `B4` et `C3`
— qui ne sont pas `D4`. Un compteur local ne peut pas savoir cela ; un
raisonnement global le voit.

Mesuré globalement (`exp3`) :

```
n = 4 : ecart MOYEN |beta - posterieur exact| = 0.1109
        ecart MAXIMUM observe                 = 1.0000
        cas ou beta = 1.0 mais posterieur = 0 : 21 (sur 20 250 paires)
n = 3 : 0.1331 / 1.0000 / 62
n = 5 : 0.0847 / 0.7500 /  0
```

---

## 8. Ce qui manque à l'agent : la puissance de comptage

### 8.1 Encodage en logique

À un instant donné, la connaissance de l'agent est un ensemble de clauses sur
les variables `X_v` = « il y a une fosse en v » :

```
pour chaque cellule traitee y :
    B(y) = 0   ->   une clause unitaire  NOT X_v  pour chaque v in N(y)
    B(y) = 1   ->   une clause (X_v1 or X_v2 or X_v3 or X_v4)   taille <= 4
contrainte globale :   exactement m fosses au total   (cardinalite)
```

### 8.2 Ce que l'agent utilise

Le lemme 2 dit exactement cela : la **seule** déduction que l'agent effectue
porte sur les **clauses unitaires** (`B(y) = 0`). Les clauses de taille ≥ 2 ne
servent jamais à déduire quoi que ce soit — elles ne servent qu'à **noter**
(`beta += 1/d`). Autrement dit l'agent fait de la **propagation unitaire**, et
rien d'autre.

La propagation unitaire est en temps linéaire. Le reste — utiliser les clauses
de taille ≥ 2 et la contrainte de cardinalité — est ce qui est dur.

### 8.3 Ce que l'énumération utilise, et qui suffit à trancher

Témoin produit par `exp5` (plateau 4x4, graine 2, étape 10) :

```
     1 S  W  .  .
     2 X  .  .  .
     3 X  .  .  X
     4 .  .  .  X
```

Percepts connus : `A1=B, A2=B, B1=-, B2=B, C1=-, C2=-, C3=B, D1=-, D2=B, D3=B`.
L'énumération ne laisse subsister **qu'une seule** configuration compatible :
la vraie. Elle donc décidé du statut de **toutes** les cellules.

Pour `A4` : comptage local `k=0, z=0, u=2, d=2`. Aucun voisin traité, aucune
clause unitaire ne concerne `A4` : la propagation unitaire ne peut **rien**
conclure sur `A4`, et `beta_{A4}` reste bloqué à son prior `0.25`. L'agent doit
demander à `cautious_probe`.

Mesuré (`exp3`) : des milliers de couples (cellule, étape) où l'énumération a
déjà prouvé la sûreté et l'agent non — 1 545 (n=3), 427 (n=4), 26 (n=5).

### 8.4 Le prix, chiffré

`exp8` (n = 4, 250 mondes) classe les cellules que l'agent **confie à l'oracle**
(`cautious_probe`, une étape sur deux) selon ce que les percepts déjà reçus
impliquent déjà :

```
cellules CONFIEES A L'ORACLE : 2020
   deja logiquement SURES      :  322 =  15.9%   <- calcul que l'agent ne fait pas
   deja logiquement FOSSES     :  449 =  22.2%   <- LA question NP-difficile
   logiquement INDETERMINES    : 1249 =  61.8%   <- aucun calcul ne pouvait savoir
```

Et pour contrôle, 100 % des cellules où l'agent est entré étaient logiquement
sûres (le corollaire 1, dans l'autre sens).

C'est la facture. Elle dit trois choses distinctes :

1. **15.9 %** : un calculateur complet aurait répondu. L'agent ne l'a pas fait.
   C'est de la **puissance de calcul externalisée**.
2. **22.2 %** : il s'agissait de la question « cette cellule est-elle
   *nécessairement* une fosse ? » — décidée, là encore, par le monde et non par
   l'agent. C'est la question **NP-difficile** elle-même, et l'agent n'y répond
   pas : il la repose.
3. **61.8 %** : les percepts ne décident pas. Ce n'est pas du calcul qui
   manque, c'est de l'**information**. Aucune machine, ni classique ni
   quantique, ne peut déduire un fait que les données ne fixent pas.

Un algorithme ne peut pas être crédité des réponses qu'on lui a lues à
l'oreille.

---

## 9. Où est l'exponentielle (mesuré)

Le nombre de placements à considérer pour décider exactement est

```
K(n) = C(n^2 - 1, m),   m = round(0.25 n^2)
```

| n | m | K(n) |
|---|---|---|
| 3 | 2 | 28 |
| 4 | 4 | 1 365 |
| 5 | 6 | 134 596 |
| 6 | 9 | 70 607 460 |
| 7 | 12 | 69 668 534 468 |
| 8 | 16 | 366 395 202 809 685 |
| 10 | 25 | 1.8 10^26 |

Rapport `K(n+1)/K(n)` : ×49, ×99, ×525, ×987, ×5 259, ×9 649, ×51 449.
C'est `2^(Θ(n^2))`, c'est-à-dire exponentiel **en la taille de l'entrée**
(l'entrée fait `n^2` cellules).

Pendant ce temps, la boucle de `Dev_wumpus.py` fait **exactement `n^2`
itérations**, toujours, quel que soit le monde (`exp1`, `exp4`), et ~50 %
d'entre elles appellent l'oracle prudent (`exp4` : 47.6 % à 50.9 % pour
n = 3 à 10). Deux courbes, un seul programme : la boucle est polynomiale, le
travail est ailleurs.

---

## 10. Deux régimes de la bibliothèque, même algorithme

Comme `lib/wumpus2.py` a disparu, on ne sait pas ce que rendait
`cautious_probe`. On a testé les deux lectures (`exp7`, 600 mondes par ligne) :

| n | variante A (l'oracle dit la vérité) | variante B (l'oracle est muet) |
|---|---|---|
| | entrées justifiées / empruntées / **aucune** : morts | idem : morts |
| 4 | 49.9 % / 50.1 % / **0.0 %** : 0 | 24.2 % / 17.3 % / **58.5 %** : 552 |
| 8 | 55.8 % / 44.2 % / **0.0 %** : 0 | 11.9 % / 4.4 % / **83.7 %** : 600 |
| 10 | 56.7 % / 43.3 % / **0.0 %** : 0 | 7.5 % / 3.0 % / **89.5 %** : 600 |

Coût moyen n = 4 : **22.6** en A, **934.8** en B.

Lecture, et c'est important pour l'argument de complexité :

* La variante A confirme le corollaire 1 **au-delà du lemme** : la catégorie
  « aucune justification » est vide, donc chaque entrée repose sur un fait
  réellement observé.
* Mais ~50 % de ces justifications viennent de cellules **que l'agent n'a
  jamais visitées** : il les tient de l'oracle. Sa preuve est *empruntée*.
* La variante B tue l'agent par centaines : la sonorité de l'algorithme
  n'est pas inconditionnelle, elle est **conditionnée à la véracité des
  percepts que l'oracle fournit pour des cellules où l'agent n'est jamais
  entré**. Un programme dont la correction dépend d'une hypothèse non prouvée
  sur une boîte noire ne prouve rien.

---

## 11. Énoncés de complexité, avec le degré de preuve de chacun

Soit le langage

```
WW-SURE = { (plateau, percepts, x) : toute affectation de m fosses compatible
                                      avec les percepts a x hors de P }
```

* **`WW-SURE` est dans coNP.** Preuve donnée ici : un certificat du complément
  est une affectation de `m` fosses, vérifiable en `O(n^2)`.
* **La version sans cardinalité est dans P**, par un algorithme linéaire
  (implémenté dans `noyau.possible_uncounted`) : sans la contrainte « exactement
  m fosses », mettre une fosse partout où ce n'est pas interdit satisfait
  toutes les clauses `B=1`. **La dureté du problème vient donc exactement de la
  contrainte de comptage global** — celle que l'agent ne manipule jamais.
* **La dureté NP-complète de `WW-SURE` avec cardinalité sur grille n'est pas
  démontrée dans ce dossier.** La réduction naturelle passe par *hitting set*
  sur les voisinages (ou, en cherchant du côté de l'aimant de Potts, par une
  fonction de partition). C'est un travail à part entière, et l'honnêteté
  consiste à le marquer comme conjecturé ici.
* **Exactitude ⟹ effondrement.** Ce qui est certain, c'est la *conditionnelle* :
  calculer la postérieure exacte, c'est calculer un rapport
  `N_x / N` de deux comptages `#P`. Un algorithme polynomial pour cela donnerait
  `FP^#P = FP`, donc `P = NP` (et même `P = P^#P`), donc l'effondrement de la
  hiérarchie polynomiale. Approximer ce comptage en donnerait un FPRAS, ce qui
  (théorème de Stockmeyer) entraîne `NP = RP`. C'est *exactement* la porte par
  où l'argument de l'autre IA est passé.
