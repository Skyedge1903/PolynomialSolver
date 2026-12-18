# Note de recherche — Décomposition exacte par noyaux terminaux

**Version : 7 décembre 2026**  
**Aucun accès au réseau ; raisonnement, code et validations locaux uniquement.**

## Résumé

On étudie un système fini de règles définies de Horn `P -> q`. Une graine est un ensemble de variables connues initialement ; elle est génératrice si sa fermeture Horn est tout l'univers.

La famille des graines minimales peut être très grande. Une énumération globale peut donc être impossible même lorsque le système possède une structure simple.

La présente note établit un résultat de factorisation exact : une décomposition récursive par fermeture des faits et composantes fortement connexes du graphe de dépendance partitionne toutes les obstructions minimales. Il en résulte que **toutes les graines génératrices minimales se factorisent en produit cartésien de familles locales**, sans énumérer les obstructions.

On en déduit un algorithme exact FPT paramétré par la taille maximale d'un noyau terminal. Il calcule la graine pondérée optimale, le nombre exact de graines minimales, le nombre de graines optimales, les marginales d'inclusion et le polynôme des coûts, en gardant une représentation factorisée.

Il s'agit d'une conséquence algorithmique construite ici à partir de la décomposition SCC déjà présente dans le laboratoire. La priorité académique de cette combinaison n'est pas revendiquée sans revue bibliographique spécialisée.

---

## 1. Modèle et définitions

Soit `V={1,...,n}` et un ensemble fini de règles définies de Horn

\[
P\to q,\qquad P\subseteq V,\ q\in V.
\]

La fermeture `cl(B)` est le plus petit ensemble contenant `B` et stable par toutes les règles. Une graine `B` est génératrice si `cl(B)=V`.

Un ensemble non vide `S` est un stopping set si

\[
q\in S,\ P\to q\quad\Longrightarrow\quad P\cap S\ne\varnothing.
\]

On rappelle l'équivalence fondamentale :

\[
B\text{ génère }V
\iff
B\cap S\ne\varnothing\quad\text{pour tout stopping set minimal }S.
\]

Les coûts des variables sont supposés strictement positifs lorsqu'on parle de graine de coût minimal ; cette hypothèse garantit qu'un optimum pondéré est inclusion-minimal.

## 2. Graphe de dépendance et noyaux terminaux

Pour un univers courant `U⊆V`, on projette chaque règle dont la conclusion appartient à `U` en remplaçant son prémisse `P` par `P∩U`. Cette projection préserve exactement la condition stopping pour les sous-ensembles de `U` : pour `S⊆U`, on a `(P∩U)∩S=P∩S`.

On supprime ensuite :

- les règles tautologiques dont la conclusion appartient déjà au prémisse ;
- les prémisses redondantes pour une même conclusion : si `P1⊆P2`, la règle `P2→q` est impliquée par `P1→q` et n'ajoute aucune contrainte stopping.

On note `F_U=cl_U(∅)` l'ensemble des faits dérivables sans graine et `K_U=U\F_U` les variables actives.

Le graphe de dépendance `D_U` a pour sommets `K_U` et contient l'arc `p→q` lorsqu'une règle non tautologique `P→q` vérifie `p∈P∩K_U` et `q∈K_U`.

**Décomposition récursive.**

1. Partir de `U=V`.
2. Projeter les règles sur `U` et supprimer les redondances ci-dessus.
3. Calculer `F_U`; arrêter si `K_U=∅`.
4. Calculer les SCC de `D_U`.
5. Si `D_U` a une seule SCC, la retourner comme noyau terminal.
6. Sinon, recommencer récursivement sur chaque SCC.

Les noyaux terminaux obtenus sont deux à deux disjoints. Les variables qui n'appartiennent à aucun noyau sont dites irrélevantes pour les obstructions ; elles appartiennent à la fermeture de faits à une étape de la récursion, ou ont été éliminées par une projection devenue factuelle.

## 3. Lemme : toute obstruction minimale est contenue dans une SCC

### Lemme 1

Dans un système projeté sur `U`, toute obstruction minimale `S` évite `F_U` et est contenue dans une composante fortement connexe de `D_U`.

### Preuve

**Évitement des faits.** Supposons `S∩F_U≠∅`. Prenons le premier élément `q` de `S` qui apparaît dans une dérivation de `F_U` depuis l'ensemble vide. La règle qui dérive `q` a toutes ses prémisses déjà dérivées avant `q`, donc aucune prémisse dans `S`. Cela contredit la propriété stopping de `S`. Ainsi `S⊆K_U`.

**Connexité forte.** La minimalité de `S` équivaut à l'hyper-reachabilité interne : pour tout `x∈S`, la fermeture du singleton `{x}` dans le système projeté sur `S` est `S`. Fixons `x,q∈S`. Dans une dérivation de `q` depuis `{x}`, regardons la première activation de chaque variable `z≠x`. Elle utilise une règle `P→z` dont le prémisse intersecté avec `S` est non vide (car `S` est stopping) et déjà atteint. Il existe donc `p` déjà atteint dans `P∩S`, d'où l'arc `p→z` dans `D_U[S]`. Les activations fournissent un chemin dirigé de `x` vers `q`. Comme `x,q` sont arbitraires, `D_U[S]` est fortement connexe. 

Ainsi `S` est contenu dans une SCC. `□`

## 4. Théorème de factorisation par noyaux terminaux

Soient `C1,...,Ct` les noyaux terminaux de la décomposition récursive. Pour chaque `Ci`, définissons le système local en conservant les règles dont la conclusion appartient à `Ci` et en intersectant chaque prémisse avec `Ci`.

### Théorème 1 — Partition des obstructions

Tout stopping set minimal du système initial est contenu dans un et un seul noyau terminal `Ci`. Réciproquement, les stopping sets minimaux du système local sur `Ci` sont exactement les stopping sets minimaux du système initial qui sont contenus dans `Ci`.

### Preuve

À chaque appel récursif sur `U`, le lemme 1 montre que toute obstruction minimale de ce système projeté évite les faits et se trouve dans une seule SCC. On poursuit dans cette SCC. Comme `U` diminue strictement à chaque séparation ou élimination factuelle, le processus termine dans un noyau terminal unique.

Pour `S⊆Ci`, toutes les règles de conclusion dans `S` ont la même intersection avec `S` avant et après projection, puisque `(P∩Ci)∩S=P∩S`. Le prédicat stopping est donc identique. La minimalité par inclusion l'est également. Enfin, les noyaux étant disjoints, l'appartenance est unique. `□`

### Théorème 2 — Produit cartésien des graines minimales

Soit `Gi` la famille des graines génératrices inclusion-minimales du système local sur `Ci`. Alors la famille `G` de toutes les graines génératrices inclusion-minimales du système initial est

\[
\boxed{\mathcal G=\{B_1\cup\cdots\cup B_t:\ B_i\in\mathcal G_i\}.}
\]

### Preuve

Une graine est génératrice si et seulement si elle rencontre tous les stopping sets minimaux. D'après le théorème 1, ces obstructions forment une union disjointe de familles locales supportées chacune dans un `Ci`. Le fait de les rencontrer se sépare donc par bloc : `B` est génératrice si et seulement si `B∩Ci` rencontre toutes les obstructions locales de `Ci`, autrement dit génère le système local.

Si `B` est inclusion-minimale, chaque `B∩Ci` est localement minimal, sinon on pourrait le réduire sans perdre la génération globale. Réciproquement, l'union de générateurs locaux minimaux est globalement minimale : retirer un élément détruit la génération dans son bloc, donc laisse une obstruction locale non rencontrée. Les variables hors des noyaux ne sont dans aucune obstruction et ne peuvent appartenir à une graine inclusion-minimale. `□`

## 5. Conséquences pondérées et statistiques exactes

Pour des coûts positifs `w(v)`, le théorème 2 donne immédiatement :

\[
\boxed{OPT_w(H)=\sum_{i=1}^{t}OPT_w(H_{Ci}).}
\]

Le nombre de graines minimales se factorise :

\[
|\mathcal G|=\prod_i |\mathcal G_i|.
\]

Le nombre de graines optimales se factorise de la même façon, en ne gardant dans chaque bloc que les générateurs locaux de coût local minimal.

La distribution des coûts se représente par un polynôme générateur. Si

\[
P_i(z)=\sum_{B\in\mathcal G_i} z^{w(B)},
\]

alors

\[
\boxed{P_H(z)=\prod_i P_i(z).}
\]

Sous la loi uniforme sur les graines minimales globales, les choix locaux sont indépendants et uniformes dans chaque `Gi`. Les marginales d'inclusion se calculent donc localement, sans énumérer le produit global.

## 6. Algorithme exact FPT dans la taille maximale d'un noyau

Posons

\[
\kappa(H)=\max_i |C_i|.
\]

L'algorithme `factor_minimal_generators_by_nuclei` procède ainsi :

1. calculer la décomposition récursive en noyaux terminaux ;
2. pour chaque `Ci`, construire le système local compactement indexé ;
3. énumérer les `2^{|Ci|}` sous-ensembles locaux ;
4. conserver les générateurs et tester leur minimalité en vérifiant que toute suppression d'un seul élément détruit la génération ;
5. stocker chaque famille locale, jamais leur produit global.

Le test de minimalité par suppressions unitaires est valide pour toute fermeture monotone : si un sous-ensemble propre `D⊊B` générait, alors pour n'importe quel `v∈B\D`, le sur-ensemble `B\{v}` générerait aussi.

### Théorème 3 — Complexité paramétrée

Soient `n` le nombre de variables, `m` le nombre de règles et `L` la somme des tailles de prémisses. La décomposition récursive a un nombre polynomial d'appels. L'énumération locale examine au plus `Σ_i 2^{|Ci|}≤n 2^κ` candidats. Avec un calcul de fermeture local et au plus `κ` tests de suppression par candidat générateur, on obtient une borne conservatrice

\[
\boxed{O\left(\kappa 2^{\kappa}\operatorname{poly}(n,m,L)\right).}
\]

Le problème pondéré est donc FPT paramétré par `κ`. Pour `κ` fixé, la minimisation pondérée, le comptage des graines minimales, le comptage des optimums, les marginales et le polynôme de coût sont calculés en temps polynomial (en opérations arithmétiques, sans compter la taille des sorties symboliques/exactes).

**Limite importante.** La taille `κ` peut être `n` sur un noyau fortement connexe complexe. Le résultat ne rend pas le problème général polynomial. La valeur de `κ` est calculable en temps polynomial depuis la base Horn.

## 7. Algorithme et implémentation

Fichier : `src/horn_nucleus_factorization.py`.

- `factor_minimal_generators_by_nuclei(system, max_nucleus_size=...)` produit les facteurs locaux et refuse explicitement les noyaux dépassant la limite demandée.
- `NucleusFactorization.minimum_weight_generator(weights)` calcule une graine optimale et son coût exact rationnel.
- `NucleusFactorization.statistics(weights)` calcule le nombre total de graines minimales, le nombre d'optimums, les marginales et le polynôme global des coûts.
- `verify_factorization` vérifie les graines locales fournies et la partition des variables. La complétude du produit repose sur les théorèmes 1 et 2 ; les expériences différentielles la vérifient indépendamment sur les petites instances.

## 8. Validation différentielle et mise à l'échelle

Script : `experiments/experiment_terminal_nucleus_factorization.py`.

- 200 systèmes aléatoires de 1 à 8 variables.
- Pour chaque système : comparaison de la famille complète des graines minimales factorisées avec une énumération globale des `2^n` graines.
- Comparaison du coût pondéré optimal local avec l'optimum global par force brute.
- 1 000 blocs indépendants à deux variables, soit 2 000 variables et 2 000 règles.

Résultats de l'exécution locale :

- 200/200 familles de graines minimales exactement identiques à la force brute ;
- 200/200 optimums pondérés identiques ;
- 1 000 noyaux terminaux de taille 2 ;
- 4 000 sous-ensembles locaux examinés ;
- nombre global exact de graines minimales : `2**1000` (302 chiffres) ;
- coût minimal unitaire : 1 000 ; nombre d'optimums : `2**1000` ;
- temps observé pour la grande instance : environ 0,126 seconde dans l'environnement de test. Les temps sont indicatifs.

Le résultat est enregistré dans `results/terminal_nucleus_factorization.json`.

## 9. Positionnement et originalité

Cette note n'affirme pas que la décomposition SCC, l'énumération locale ou les problèmes de clés / générateurs minimaux sont nouveaux en soi. Le résultat établi ici est la chaîne de conséquences formelles pour le modèle défini : noyaux terminaux récursifs, partition des obstructions, produit des familles de générateurs, puis algorithme exact FPT en la taille maximale d'un noyau avec statistiques exactes.

La priorité académique de cette synthèse et de l'algorithme pondéré reste à établir par une revue bibliographique spécialisée. Aucun accès au web n'a été utilisé dans cette étape, conformément à la consigne.

## 10. Pistes consignées

1. **Réduire davantage `κ` sans énumérer les graines locales.** Chercher une décomposition par séparateurs de règles ou une notion de largeur hybride SCC–incidence.
2. **Énumération compacte.** Remplacer les listes locales de générateurs par un ZDD/BDD ou un circuit monotone permettant count, marginals et sampling.
3. **Fiabilité corrélée.** La factorisation produit s'applique si les pannes de facteurs sont indépendantes ; pour des pannes corrélées, étudier un graphe de facteurs et une DP sur sa treewidth.
4. **Robustesse.** Calculer localement les transversaux `r`-robustes ; éviter de construire toutes les obstructions.
5. **Paramètre de cooccurrence latent.** Détecter les facteurs fins à partir des règles seules, sans énumérer les obstructions.
6. **Meilleures bornes de `κ`.** Exploiter les prémisses dominées, les variables dérivables, les dominions et les séparateurs.
7. **Statut W[2].** Comparer le paramètre `κ` à la réduction Set Cover ; identifier des classes où `κ` reste borné mais les autres paramètres usuels sont grands.
8. **Certificats indépendants.** Développer un vérificateur de la décomposition terminale et des facteurs qui n'appelle pas le même code que le solveur.

## 11. Registre de rigueur

- **Démontré ici :** chaque obstruction minimale se trouve dans un noyau terminal ; les obstructions se partitionnent ; les familles de générateurs minimaux se factorisent ; le coût pondéré et les statistiques locales se composent ; l'algorithme est FPT en `κ`.
- **Vérifié expérimentalement :** 200 instances aléatoires exhaustives jusqu'à 8 variables et une famille à 1 000 noyaux de taille 2.
- **Non démontré :** que `κ` est strictement plus petit que les paramètres connus sur des familles naturelles larges ; que le présent algorithme améliore l'état de l'art.
- **Conjectural / à étudier :** réduction directe de `κ` et représentation symbolique des familles locales.
- **Conduite :** aucune recherche web ; toute nouvelle piste est ajoutée au carnet maître et marquée démontrée, expérimentale, conjecturale ou réfutée.
