# Note de recherche — Fiabilité exacte sous budget par noyaux terminaux

**Date : 7 décembre 2026. Méthode : aucune recherche en ligne ; preuves et expériences locales.**

## 1. Objet

On considère un système fini de règles définies de Horn `P -> q` sur un univers `V`. Pour une sélection initiale `B`, on suppose que chaque variable sélectionnée `v` peut échouer indépendamment avec probabilité `q_v`. Après les défaillances, la fermeture Horn des variables survivantes doit contenir tout `V`.

Chaque variable `v` coûte un entier positif `c_v` à inspecter. Avec un budget entier `C`, on veut choisir `B` maximisant la probabilité de reconstruction.

Le modèle suppose des règles déterministes, des défaillances indépendantes entre variables et des coûts entiers positifs. Les résultats probabilistes ne se factorisent pas de cette façon en présence de défaillances corrélées entre noyaux.

## 2. Décomposition déterministe

La décomposition récursive par fermeture des faits et SCC du graphe de dépendance fournit des noyaux terminaux disjoints `K_1,...,K_t`. Toute obstruction minimale (stopping set minimal) est contenue dans exactement un noyau terminal. La projection des règles sur un noyau conserve la condition stopping pour tout sous-ensemble de ce noyau.

Il en résulte le critère :

`cl(B)=V` si et seulement si chaque restriction locale `B_i=B∩K_i` génère son noyau.

On note `cl_i` la fermeture du système projeté sur `K_i`.

## 3. Fiabilité locale exacte

Pour un choix local `A⊆K_i`, et pour un sous-ensemble survivant `T⊆A`, la probabilité que précisément les éléments de `T` survivent est

\[
 p_i(T\mid A)=\prod_{v\in T}(1-q_v)\prod_{v\in A\setminus T}q_v.
\]

La fiabilité locale est donc

\[
 R_i(A)=\sum_{T\subseteq A:\,\operatorname{cl}_i(T)=K_i}
 \prod_{v\in T}(1-q_v)\prod_{v\in A\setminus T}q_v.
\tag{1}
\]

Cette formule calcule la probabilité que les variables observées qui survivent suffisent à reconstruire le noyau.

## 4. Théorème de factorisation probabiliste

**Théorème 1.** Pour toute sélection `B`, en posant `B_i=B∩K_i`,

\[
\boxed{R(B)=\prod_{i=1}^{t}R_i(B_i).}
\]

**Preuve.** La reconstruction globale équivaut à la reconstruction de chaque noyau. Les noyaux ont des supports disjoints. Les événements locaux dépendent donc d'ensembles disjoints de variables de panne ; sous l'hypothèse d'indépendance des défaillances, ils sont indépendants. La probabilité de leur intersection est le produit des probabilités locales. CQFD.

Les variables classées comme dérivables par la fermeture initiale ou comme extérieures aux noyaux n'ont pas besoin d'être sélectionnées : elles sont reconstruites dès que les noyaux actifs le sont. Avec des coûts strictement positifs, les sélectionner ne peut améliorer l'optimum.

## 5. Programmation dynamique exacte sous budget

Pour chaque noyau `K_i`, on énumère les choix `A⊆K_i`, leur coût `c_i(A)=Σ_{v∈A}c_v` et leur fiabilité `R_i(A)`. À coût local identique, seul le choix de fiabilité maximale doit être conservé.

Définissons `D_i(c)` comme la meilleure probabilité produit sur les `i` premiers noyaux avec coût total exactement `c`. Alors

\[
D_0(0)=1,
\]

et

\[
\boxed{
D_i(c)=\max_{A\subseteq K_i,\ c_i(A)\le c}
 D_{i-1}(c-c_i(A))R_i(A).
}
\tag{2}
\]

La réponse est `max_{0≤c≤C} D_t(c)`. L'algorithme mémorise les choix locaux pour reconstruire une sélection optimale. Les probabilités sont des fractions exactes ; aucune erreur d'arrondi n'intervient.

La récurrence est exacte car, à coût déjà fixé, multiplier une fiabilité antérieure par une même fiabilité locale non négative préserve l'ordre des solutions antérieures.

## 6. Complexité

Soit `κ=max_i |K_i|` et `L_i` la taille de l'encodage du noyau i (variables, règles et incidences). Pour calculer toutes les options d'un noyau de taille `k`, il faut considérer chaque choix `A⊆K_i`, puis chaque scénario de survivants `T⊆A`. Le nombre total de couples `(A,T)` avec `T⊆A` vaut

\[
\sum_{A\subseteq K_i}2^{|A|}=3^k.
\]

Une évaluation de fermeture est linéaire en la taille de l'encodage local avec l'algorithme à compteurs. Une borne conservatrice pour la préparation des options est donc

\[
O\!\left(\sum_i 3^{|K_i|}\,L_i\right).
\]

La programmation dynamique prend au plus

\[
O\!\left(C\sum_i2^{|K_i|}\right)
\]
transitions, avec une mémoire `O(C)` pour les valeurs et des pointeurs de reconstruction. Le calcul est donc exact, FPT en `κ` et pseudo-polynomial en le budget entier `C`, en nombre d'opérations arithmétiques. La complexité en bits dépend aussi de la taille des numérateurs et dénominateurs des fractions exactes, qui peut croître avec le nombre de noyaux.

Ce résultat n'implique pas un algorithme polynomial lorsque `κ` peut être aussi grand que `|V|`. Il exploite la structure des instances dont les noyaux terminaux restent petits.

## 7. Expériences reproductibles

### 7.1 Différentiel supplémentaire

Un script indépendant génère 200 systèmes Horn aléatoires de 1 à 8 variables. Pour chaque instance, il tire des règles, des coûts entiers positifs, des probabilités rationnelles de panne et un budget. Il compare le résultat factorisé à une énumération globale qui examine toutes les sélections et tous leurs scénarios de panne, en calculant directement la fermeture Horn originale.

Résultat : `200/200` fiabilités optimales et coûts optimaux correspondent exactement.

Un premier différentiel séparé de 84 instances (1 à 7 variables) est également conservé.

### 7.2 Famille de 1 000 noyaux de taille 2

Pour chaque `i=1,...,1000`, prendre deux variables `a_i,b_i` et deux règles `a_i -> b_i` et `b_i -> a_i`. Chaque noyau terminal a deux variables. La sélection locale vide ne reconstruit rien ; une seule variable a une fiabilité `9/10` ; les deux variables ont une fiabilité `99/100` lorsque chacune échoue indépendamment avec probabilité `1/10`.

Avec 2 000 variables, 2 000 règles, un coût unitaire et un budget `C=1500`, tout plan de fiabilité strictement positive doit sélectionner au moins une variable dans chaque paire. Les 500 places restantes permettent de doubler 500 noyaux. L'optimum exact est donc

\[
\boxed{R^*=(9/10)^{500}(99/100)^{500}}
\approx 8.686643900269858\times10^{-26}.
\]

Une sélection optimale comporte 500 noyaux avec une variable sélectionnée et 500 noyaux avec deux variables sélectionnées.

Mesure dans l'environnement de test : 4 000 options locales, 9 000 scénarios locaux de panne, 3 750 000 transitions DP, 1 475 chiffres au numérateur et 1 501 au dénominateur de la fraction finale, environ 17.77 secondes. Le temps est indicatif, dépend de la machine et ne constitue pas une garantie asymptotique.

### 7.3 Tests logiciels

`python -m unittest discover -s tests -v` : 29 tests réussis au dernier passage, en 2.524 s. Les tests incluent le différentiel de la DP contre la force brute sur de petites instances.

Le script `experiments/experiment_budgeted_reliability_extended.py` reproduit le différentiel de 200 instances et le benchmark de 1 000 noyaux.

## 8. Limites et suites

1. **Pannes corrélées.** La factorisation probabiliste tombe si les événements de panne de noyaux différents sont dépendants. Une extension naturelle consiste à construire un graphe de dépendance des pannes et effectuer une DP sur sa treewidth.
2. **Noyaux trop grands.** L'énumération locale `3^κ` devient coûteuse. On peut la remplacer, dans certains cas, par une DP locale sur une décomposition arborescente ou une représentation symbolique des familles de sous-ensembles.
3. **Budget multidimensionnel.** Plusieurs ressources (temps d'inspection, coût financier, énergie) produisent une DP multidimensionnelle, pseudo-polynomiale dans le produit des budgets.
4. **Dépendances conditionnelles.** Des probabilités de panne conditionnelles peuvent être traitées via un modèle probabiliste graphique, mais la simple formule produit ne suffit plus.
5. **Certification.** Chaque solution doit être accompagnée des sélections locales, des fiabilités rationnelles et des tables DP pour rendre le résultat auditable.

## 9. Statut scientifique

**Démontré dans le modèle fini défini :** la factorisation de la fiabilité sous noyaux disjoints et pannes indépendantes ; l'exactitude de la programmation dynamique ; les bornes d'opérations indiquées.

**Validé expérimentalement :** 200 différentielles supplémentaires, 84 précédentes, et le cas construit de 1 000 noyaux.

**Non revendiqué :** une percée mondiale ou une résolution générale polynomialement efficace. La décomposition par noyaux est le prétraitement structurel ; lorsque les noyaux sont grands, le coût exponentiel local subsiste.
