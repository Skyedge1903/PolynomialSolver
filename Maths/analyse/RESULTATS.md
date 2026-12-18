# Journal des mesures

Tout ci-dessous est la sortie **brute** des scripts du même dossier, exécutés
le 2026-12-08 sur Python 3.12.10, plateau reconstruit `lib/wumpus2.py`
(n = 4 par défaut, densité de fosses 0.25).

Pour reproduire : `py analyse\exp1_terminaison.py`, etc. depuis `Maths\`.

---

## Contrôles qualité — trois bogues d'instrumentation trouvés et corrigés

C'est la partie la plus utile de ce journal : les trois erreurs étaient **les
miennes**, dans mes instruments de mesure, pas dans l'algorithme étudié.

1. **Percept de départ oublié.** `get_percepts()` ne mémorisait pas le percept
   de `A1`. Tout mon oracle bayésien conditionnait donc sur un ensemble de
   percepts amputé. *Symptôme* : « vérité du monde perdue par l'oracle » = 2841
   (devrait être 0), et des chiffres faux dans `exp3`. *Correction* : la
   bibliothèque enregistre le percept de la position courante.
2. **Mauvaise clé d'indexation.** Dans `exp3`/`debug_oracle`, je cherchais le
   percept avec le libellé `"A1"` alors que la bibliothèque indexe par couple
   `(0,0)` → percept traité comme vide → oracle empoisonné. *Symptôme* : pertes
   de la vérité dès l'étape 0, visible dans `analyse\debug_oracle.py`.
   *Correction* : décodage avant lookup. Après correction :
   `verite_perdue = 0`, `min configurations >= 1`.
3. **Agrégat faux.** `ecart MAXIMUM` était **somme** des maxima par monde au
   lieu d'être leur maximum → « 282.4 », valeur impossible. *Correction* dans
   `exp3` → le vrai maximum est `1.0000`.

Sans l'auto-contrôle n°1 (« la vérité du monde doit rester parmi les
configurations compatibles »), les chiffres ci-dessous auraient eu l'air
normaux et seraient restés faux.

---

## `exp1` — terminaison (`analyse/exp1_terminaison.py`, 2000 mondes par ligne)

```
--- n = 3  (2000 mondes) ---
  iterees observees            : [9]   (n**2 = 9)
  appels d'oracle / monde      : min 9, max 9, moyenne 9.00
  appels suiv() / monde        : moyenne 32.2
  cout moyen                   : 11.08
  morts (tombe dans une fosse)  : 0/2000 = 0.0 %
--- n = 4 : [16], 16.00, 61.1, 22.70, 0 %
--- n = 5 : [25], 25.00, 99.7, 38.68, 0 %
--- n = 6 : [36], 36.00, 147.1, 58.04, 0 %
```

Une seule valeur possible du nombre d'itérations : exactement `n^2`.

## Vérification de la portée de `n` (correction d'une de mes hypothèses)

Je soupçonnais le script d'être plafonné à `n ≤ 9` (une seule colonne encodée
dans `convert()`). **C'est faux** : au-delà de 9, les colonnes deviennent de la
ponctuation (`:` `;` `<` `=` … `J`) et le décodage reste cohérent.

```
n   iterees  convert('A:')  convert('A;')  libelle max
 10      100   (0, 9)         (0, 10)       'J:'
 11      121   (0, 9)         (0, 10)       'K;'
 13      169   (0, 9)         (0, 10)       'M='
 20      400   (0, 9)         (0, 10)       'TD'
 26      676   (0, 9)         (0, 10)       'ZJ'
```

La borne réelle est `n ≤ 26` (les lignes sont des lettres `A..Z`). Elle reste
finie, mais l'objection « domaine fini ⟹ trivial » est faible : il faut lire
l'algorithme comme un schéma, et chercher la faille ailleurs. C'est ce qui a
été fait.

## `exp3` — croyance vs postérieure exacte (`analyse/exp3_exactitude.py`)

```
=== n = 3 : 400 mondes aleatoires ===
  CONTROLE  verite du monde perdue par l'oracle : 0     (doit etre 0)
  CONTROLE  minimum de configurations restantes : 1     (doit etre >= 1)
  configurations de depart par monde            : 28
  couples (cellule, etape) observes             : 17600
  FATAL      agent entre dans une vraie fosse   : 0
  INSOUND    p=0 alors que fosse possible       : 0
  INSOUND    idem, logique seche sans cardinal : 0
  INCOMPLETE oracle prouve sur, agent non       : 1545
  croyance = 1.0 mais posterieur = 0            : 62
  etapes en mode prudent (oracle gratuit)       : 1765 / 3600
  ecart MOYEN |croyance - posterieur|           : 0.1331
  ecart MAXIMUM observe                         : 1.0000
  taux d'entrees reellement risquées            : 0/1435

=== n = 4 : 150 mondes ===  1365 configs, 20250 paires, FATAL 0, INSOUND 0,
    INSOUND(sec) 0, INCOMPLETE 427, croyance1/post0 21, prudent 1193/2400,
    ecart moyen 0.1109, max 1.0000, entrees a risque 0/1057

=== n = 5 : 8 mondes ===     134596 configs, 2592 paires, FATAL 0, INSOUND 0,
    INSOUND(sec) 0, INCOMPLETE 26, croyance1/post0 0, prudent 103/200,
    ecart moyen 0.0847, max 0.7500, entrees a risque 0/89
```

## `exp4` — où est l'exponentielle (`analyse/exp4_ou_est_lexponentiel.py`)

```
=== (b) Le cout d'une decision EXACTE : nombre de configurations ===
  n   m    C(n^2-1, m)        temps de construction de l'etalon-or
  3   2                   28        0.000 s
  4   4                1,365        0.004 s
  5   6              134,596        0.367 s
  6   9           70,607,460   ABANDONNE (trop grand) >10^3 s
  7  12       69,668,534,468   ABANDONNE
  8  16   366,395,202,809,685  ABANDONNE
  9  20   3,535,316,142,212,174,320   ABANDONNE
 10  25   181,889,452,290,252,840,761,628   ABANDONNE

Facteur multiplicatif entre n et n+1 :
  n=3 -> 4 : x   48.75      n=6 -> 7 : x  986.70
  n=4 -> 5 : x   98.61      n=7 -> 8 : x 5259.12
  n=5 -> 6 : x  524.59      n=8 -> 9 : x 9648.91
                             n=9 -> 10: x51449.27

=== (a) La boucle de Dev_wumpus.py, elle, reste polynomial ===
  n   iterations  appels_oracle  pas_prudents  %_prudent  cout_moyen  temps_total
  3      9.0           9.0        4.45      49.5%      11.22     0.12s/400mondes
  4     16.0          16.0        8.15      50.9%      22.63     0.18s/400mondes
  5     25.0          25.0       11.89      47.6%      38.90     0.10s/400mondes
  6     36.0          36.0       17.80      49.4%      58.15     0.16s/400mondes
  7     49.0          49.0       23.76      48.5%      84.05     0.06s/100mondes
  8     64.0          64.0       31.97      50.0%     111.90     0.09s/100mondes
  9     81.0          81.0       38.83      47.9%     147.29     0.12s/100mondes
 10    100.0         100.0       48.91      48.9%     182.65     0.27s/100mondes
```

## `exp6` — vérification machine du lemme (`analyse/exp6_lemme_verifie.py`, 800 mondes)

```
=== n = 4, 800 mondes ===
 (1) remises a zero de la coordonnee brise  : 5358
     dont justifiees par z>=1 (sans brise)  : 5358
 (1S) remises a zero de la coordonnee puant : 9681
     dont justifiees par z>=1 (sans puant.) : 6843
     dont justifiees par wumpus tue ('W')   : 2838
 (2) entrees de l'agent                     : 5590
     dont justifiees par z>=1               : 5590
     (coordonnee puanteur)                  : 5434
 (4) lecture 'compteur normalise' p=k/d     : 28028/28028 exactes
 EXCEPTIONS : 0
```

## `exp7` — les deux régimes de l'oracle (`analyse/exp7_oracle_muet.py`, 600 mondes)

```
 n  |        A : entre   sonde   aucun  morts |        B : entre   sonde   aucun  morts | coutA  coutB
 3  |         48.4%   51.6%    0.0%     0 |         33.3%   30.5%   36.2%   405 |  11.1  685.0
 4  |         49.9%   50.1%    0.0%     0 |         24.2%   17.3%   58.5%   552 |  22.6  934.8
 5  |         53.8%   46.2%    0.0%     0 |         21.0%   11.4%   67.6%   592 |  38.6 1006.4
 6  |         52.7%   47.3%    0.0%     0 |         15.4%    7.8%   76.8%   599 |  57.8 1020.3
 8  |         55.8%   44.2%    0.0%     0 |         11.9%    4.4%   83.7%   600 | 111.4 1029.1
10  |         56.7%   43.3%    0.0%     0 |          7.5%    3.0%   89.5%   600 | 186.7 1030.8
   (49 a 50 % d'etapes chez l'oracle prudent, quel que soit n)
```

## `exp8` — la facture (`analyse/exp8_facture.py`, n = 4, 250 mondes)

```
--- n = 4, 250 mondes (controle verite perdue = 0) ---
  cellules TRAITEES EN ENTRANT      : 1730
     dont ENTAINE_SUR  (prouvable)  :  1730 = 100.0%
     dont ENTAINE_PUIT              :     0
     dont INDETERMINE                :     0 =   0.0%
  cellules CONFIEES A L'ORACLE      : 2020
     dont ENTAINE_SUR  (prouvable!)  :   322 =  15.9%  <- travail exponentiel externe
     dont ENTAINE_PUIT (prouvable!)  :   449 =  22.2%  <- la question NP-difficile
     dont INDETERMINE                :  1249 =  61.8%  <- information nue, pas du calcul
  parmi celles confiees a l'oracle, reellement une fosse : 1000 (49.5%)
```

## `exp5` — les deux témoins (`analyse/exp5_temoins.py`)

Témoin d'incomplétude (seed 2, t = 10) : l'agent laisse à l'oracle une cellule
que l'énumération a déjà réduite à **une seule** configuration possible ;
comptage local `k=0 z=0 u=2 d=2` → aucune clause unitaire ne le concerne.

Témoin de fausse probabilité (seed 3, t = 15) : `beta = 1.0000` en `D4`
(saturation : ses deux voisins ont senti la brise) alors que 0 des 10
configurations compatibles n'y met de fosse.

---

## Ce que ces nombres établissent, et ce qu'ils n'établissent pas

**Établissent** (mesure + preuve) : l'agent ne meurt jamais ; sa règle de mise
à zéro est exactement la règle logique « voisin sans brise ⟹ voisins sûrs » ;
ses deux nombres sont des compteurs normalisés `k/d`, pas des probabilités ;
l'énumération décide des faits que sa règle ne dérive jamais ; une étape sur
deux est une réponse prêtée par l'oracle, et 61.8 % de ces réponses ne sont
pas déductibles du tout.

**N'établissent pas** : la NP-dureté du problème d'inférence avec cardinalité
sur grille (non démontrée ici, §11 du théorème) ; le comportement de
l'algorithme d'origine avec la véritable bibliothèque (disparue — j'ai testé
les deux lectures possibles de `cautious_probe`, `exp7`) ; et bien sûr
n'importe quelle affirmation sur `P`, `NP` ou `BQP`, qui ne se mesure pas.

---

## Addendum — le compteur ne dépasse jamais 1 (`exp3b`, 1200 mondes)

```
valeur MAXIMALE de ma_dimension[x][0] observee : {'max': 1.0, 'seed': 1, 'n': 3}
```

Confirmation positive du point 3 ci-dessus : le « 282 » était bien mon bug
d'agrégation. La valeur maximale réellement prise par `beta` est exactement
**1.0** — le compteur sature, il ne dépasse jamais 1. C'est ce qui rend le
témoin de la section 7 du théorème si parlant : l'agent affiche `beta = 1.0`
(danger maximal, certitude) précisément là où la postérieure exacte vaut `0`.
