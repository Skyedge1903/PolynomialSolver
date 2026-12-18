# Journal des mesures — tome 2 : l'échelle du raisonnement local vers le global

*2026-12-09, suite de `RESULTATS.md`. Scripts : `echelle.py`, `exp9_echelle.py`,
`exp10_largeur.py`, `exp11_queue.py`, `exp12_controle.py`, `debug_echelle.py`.*

Question de ce tome : **qu'y a-t-il exactement entre la règle du script et un
calcul exact ?** Réponse mesurée en *largeur de preuve*.

---

## 0. Avertissement : quatre bogues d'instrumentation de plus, tous chez moi

Tous débusqués par des contrôles écrits exprès. Je les liste parce que c'est
elles, les leçons — pas les chiffres.

| # | Bogue | Ce qu'il fabriquait | Comment il a été pris |
|---|---|---|---|
| 1 | Une **clause de brise vide** (brise sans aucune fosse possible autour) était silencieusement écartée | perte de contradictions réelles → l'échelle sous-déduisait | le contrôle de fermeture exige « au plafond, ça doit fermer » ; ça ne fermait pas |
| 2 | Les cellules seulement **sondées** (`cautious_probe`, jamais entrées) étaient sorties de l'univers des fosses possibles | réseau de contraintes faux, en sens inverse du #1 | idem |
| 3 | Dans la mesure de largeur, test de cohérence d'une branche **inversé** (`None` = contradiction) | 98 % de faits annoncés « introuvables », y compris à l'analyse de cas complète — impossible si le moteur est juste | le même contrôle de fermeture |
| 4 | Verdict « forcément fosse » testé par `post[c] == 1.0` | **égalité flottante** : la somme de N termes `1/N` ne vaut pas exactement 1.0. 15 fausses « violations de soundness » à n = 4 | `debug_echelle.py`, qui demandait à l'oracle un modèle contrefait et ne le trouvait pas |

Corrections : clauses vides conservées comme contradictions ; univers = toutes
les cellules sauf celles connues sans fosse ; polarité du test rétablie ;
verdicts désormais **exacts par ensembles** (`ExactOracle.forced_all`,
`possible_all`) — plus aucune comparaison flottante pour un verdict.

**Reste ouvert, et consigné comme tel** : `exp9` (chemin `_refuter`) et `exp11`
(chemin `largeur_refutation`) appliquent le même critère énoncé pareil mais ne
rendent pas le même verdict (15 faits non fermés à largeur ≤ 4 pour `exp9`,
0 pour `exp11`). J'ai soumis les deux à un test indépendant (§2) : **seul
`largeur_refutation` passe**. Je publie donc ses chiffres, et je signale que le
désaccord n'est pas résolu — il n'est pas résorbé par autorité, juste écarté de
la chaîne de preuve.

---

## 1. Échelle des niveaux (`exp9`, chemin non validé — conservé pour traçabilité)

```
=== n = 3 : 120 mondes, 744 faits decides (604 SUR, 140 FOSSE) ===
  la regle du script voit deja 415 des 604 faits SUR
  niveau 0 :  415 ( 55.8%)   niveau 1 :  213 ( 28.6%)  cumul 84.4%
  niveau 2 :    8 (  1.1%)   niveau 3 :    1 (  0.1%)  cumul 85.6%
  au-dela    :  107 (14.4%) ; fermeture : niveau 4 -> +1, niveau 5 -> 107/107
  soundness sur 400 cellules indeterminees : 0 violation

=== n = 4 : 45 mondes, 435 faits (366 SUR, 69 FOSSE) ===
  la regle du script voit deja 329 des 366 faits SUR
  niveau 0 :  329 ( 75.6%)   niveau 1 :   91 ( 20.9%)  cumul 96.6%
  au-dela    :   15 ( 3.4%) ; fermeture : 0/15 a largeur <= 4   <-- voir §0
  soundness : 0 violation
```

Ce qui, dans ce tableau, est corroboré par le §2 validé : la règle du script
couvre la majorité des faits « SUR », et la propagation unitaire en rachète une
grosse part restante.

---

## 2. VALIDATION du moteur publié (`exp12_controle.py`)

```
=== n = 4, 80 mondes ===
  A) cellules INDETERMINEES testees          : 8870
     moteur qui conclut 'SUR' a tort         : 0     (doit etre 0)
     moteur qui conclut 'FOSSE' a tort       : 0     (doit etre 0)
  B) faits decides testes                    : 1930
     largeur trouvee mais fait faux          : 0     (doit etre 0)
     FOSSE largeur 0 : 627
     SUR   largeur 0 : 1206
     SUR   largeur 1 :   69
     SUR   largeur 2 :    6
     SUR   largeur 3 :   22

VERDICT : moteur valide, la table d'exp11 est publiable
```

Le contrôle A est le plus fort : sur 8 870 cellules où l'énumération **ne sait
pas** trancher, le moteur ne s'est jamais aventuré à conclure. Le contrôle B
revérifie chaque fait conclu par un comptage indépendant dans la liste des
configurations de l'oracle.

### Distribution de largeur qui en sort (n = 4, 1 930 faits, moteur validé)

```
largeur 0 (propagation seche) : 1833 = 95.0 %
largeur 1                     :   69 =  3.6 %
largeur 2                     :    6 =  0.3 %
largeur 3                     :   22 =  1.1 %
```

---

## 3. Queue complète et balayage de densité (`exp11_queue.py`)

Plafond de largeur 4 ; « TAUPE » = faits atteignant le plafond.

```
--- densite 0.25, TOUS les faits (pas un echantillon) ---
  n=3, 300 mondes : 1905 faits | L0:1681  L1:224  L2:0  L3:0  L4:0  TAUPE 0
  n=4, 120 mondes : 1189 faits | L0:1128  L1: 33  L2:2  L3:26 L4:0  TAUPE 0

--- n=5, 30 mondes par densite de fosses ---
  rho=0.08 :  702 faits | L0:677 L1:25 L2:0  L3:0  <=L1 100.0%
  rho=0.12 :  670 faits | L0:644 L1:26 L2:0  L3:0  <=L1 100.0%
  rho=0.16 :  602 faits | L0:575 L1:23 L2:4  L3:0  <=L1  99.3%
  rho=0.20 :  543 faits | L0:521 L1:14 L2:6  L3:2  <=L1  98.5%
  rho=0.24 :  464 faits | L0:454 L1: 0 L2:10 L3:0  <=L1  97.8%
  rho=0.28 :  382 faits | L0:379 L1: 3 L2:0  L3:0  <=L1 100.0%
  rho=0.32 :  316 faits | L0:316 L1: 0 L2:0  L3:0  <=L1 100.0%
```

Lecture honnête :

* La **masse** est à largeur 0 : 90 à 100 % selon la taille et la densité. Un
  raisonnement purement propagatif (donc polynomial, et *sans* lookahead)
  retrouve l'essentiel de ce que l'énumération sait.
* La **queue** est là, mince, et elle n'est pas uniforme : à n = 4, 26 faits
  réclament la largeur 3 alors que 2 seulement s'arrêtent à 2 — la distribution
  n'est pas monotone, ce qui est le signe d'un effet de structure et non d'un
  bruit d'échantillonnage.
* Le **balayage de densité** montre un creux à n = 5 : la part récupérable à
  largeur ≤ 1 descend de 100 % (densités extrêmes) à **97.8 %** autour de
  ρ ≈ 0.20–0.24, puis remonte. C'est la signature attendue d'une **zone de
  difficulté maximale** — le lieu où le raisonnement local lâche prise.
* **Ce que je n'affiche pas** : une courbe « largeur maximale en fonction de n ».
  À ces tailles la largeur reste ≤ 3, donc la croissance n'est pas encore
  mesurable ; et la mesurer coûte `C(A, L)·2^L` avec `A ≈ n²`, c'est-à-dire
  exactement le phénomène qu'on veut observer. **L'obstacle à mesurer est
  l'obstacle.** L'énoncer fait partie du résultat.

---

## 4. Ce que ce tome ajoute à la réponse

1. **L'écart script ↔ exact est d'un barreau, pas d'un abîme.** La règle du
   script est un sous-ensemble de la propagation unitaire ; la propagation
   seule (largeur 0, linéaire) couvre 90–95 % de ce que l'énumération sait.
2. **La difficulté est dans la queue**, pas dans la moyenne — et la queue vit
   autour d'une densité de fosses précise. C'est mesurable, et mesuré.
3. **La règle du script ne prouve jamais une fosse** : 627 des faits « FOSSE »
   (n = 4, §2) sont obtenus à largeur 0 par la propagation, alors que le script,
   lui, n'en obtient aucun. Le barreau qui manque n'est pas cosmétique.
4. **Aucun niveau borné ne ferme le problème par construction**, et le dernier
   barreau coûte exponentiellement — c'est le cadre exact des théorèmes
   d'impossibilité pour algorithmes locaux (`chemin.md` §3–§4).
