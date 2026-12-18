# Reconstruction Horn : factorisation fine, tolérance aux pannes et optimisation fiable

## Note de recherche — 7 décembre 2026

### Résumé

On considère un système fini de règles définies de Horn sur un univers de variables \(V\). Une graine \(B\subseteq V\) est un ensemble d'éléments connus initialement ; elle est génératrice lorsque sa fermeture vaut \(V\).

La dualité fermeture–stopping sets transforme le problème en un problème de transversal : une graine génère tout le système si et seulement si elle rencontre chaque stopping set minimal. Une décomposition récursive par fermeture de l'ensemble vide et composantes fortement connexes donne des blocs sûrs, mais ces blocs peuvent être trop gros. La présente note ajoute une seconde décomposition, canonique une fois les obstructions minimales connues : les composantes du graphe de cooccurrence des obstructions. Elles donnent la factorisation la plus fine possible sur des supports disjoints.

Cette structure permet ensuite de traiter deux objectifs pratiques :

1. **Tolérance adversariale à \(r\) pertes** : une graine survit à toute suppression de \(r\) éléments si et seulement si elle rencontre chaque stopping set minimal en au moins \(r+1\) éléments.
2. **Fiabilité probabiliste sous budget** : lorsque les défaillances des éléments inspectés sont indépendantes, la probabilité de reconstruction se factorise par composante. Une programmation dynamique knapsack calcule exactement le meilleur plan sous budget entier.

Le prototype utilise des fractions exactes. Il a été comparé à la force brute sur 8 000 systèmes normalisés à trois variables, 560 petits systèmes aléatoires, 210 instances pondérées et des séries de tests robustes/probabilistes.

La factorisation SCC des clés relationnelles possède un antécédent explicite dans Saiedian–Spencer (1996). Les stopping sets et les transversaux multiples sont également des objets classiques. La contribution candidate ici est l'intégration de la décomposition en noyaux, de la factorisation fine par cooccurrence, de la tolérance aux pannes et de l'optimisation probabiliste budgétée dans un solveur Horn exact. Sa priorité académique n'est pas revendiquée.

---

## 1. Modèle et obstruction

Un système défini de Horn est une famille finie

\[
\mathcal R=\{P\to q: P\subseteq V,\ q\in V\}.
\]

Pour une graine \(B\), sa fermeture \(\operatorname{cl}(B)\) est le plus petit ensemble contenant \(B\) et fermé par les règles.

Un ensemble non vide \(S\subseteq V\) est un *stopping set* lorsque

\[
\forall(q\in S),\ \forall(P\to q)\in\mathcal R,
\qquad P\cap S\ne\varnothing.
\tag{1}
\]

Il ne contient donc aucun élément qui puisse être le premier à être dérivé à partir de l'extérieur de \(S\).

### Lemme 1 — Dualité fermeture-obstruction

\[
S\text{ est un stopping set}
\iff V\setminus S\text{ est fermé}.
\]

**Preuve.** Le complément \(C=V\setminus S\) est fermé exactement lorsqu'aucune règle dont la prémisse est incluse dans \(C\) ne conclut dans \(S\). C'est équivalent à (1). \(\square\)

### Corollaire 1 — Critère de génération

\[
\operatorname{cl}(B)=V
\iff
B\cap S\ne\varnothing\quad\text{pour tout stopping set minimal }S.
\tag{2}
\]

Ainsi, les générateurs sont les transversaux de l'hypergraphe des stopping sets minimaux. Les générateurs minimaux par inclusion sont exactement ses transversaux minimaux.

---

## 2. Décomposition grossière par noyaux

Pour \(U\subseteq V\), projeter chaque règle de conclusion \(q\in U\) en \((P\cap U)\to q\), puis poser

\[
K(U)=U\setminus\operatorname{cl}_{\mathcal R|U}(\varnothing).
\]

C'est le plus grand stopping set du système projeté. Tout stopping set inclus dans \(U\) est contenu dans \(K(U)\).

Construire le digraphe de dépendance sur \(K(U)\), avec un arc \(p\to q\) lorsqu'une règle de conclusion \(q\) possède \(p\) dans sa prémisse projetée. Tout stopping set minimal est contenu dans une composante fortement connexe : dans le graphe induit par un stopping set minimal, une composante source du graphe de condensation est elle-même un stopping set ; la minimalité force donc une seule composante.

On peut répéter l'opération sur chaque composante. Cela donne des blocs terminaux disjoints ; aucun stopping set minimal n'est coupé par la décomposition. Les règles d'un bloc sont projetées sur ce bloc.

Cette décomposition est sûre, mais pas toujours la plus fine possible.

### Exemple : une SCC peut cacher deux facteurs indépendants

Considérons quatre variables et les règles

\[
\{0,2\}\to1,\quad \{1\}\to0,\quad
\{0,2\}\to3,\quad \{3\}\to2.
\tag{3}
\]

Le graphe de dépendance est fortement connexe sur les quatre sommets. Pourtant, les stopping sets minimaux sont exactement

\[
S_1=\{0,1\},\qquad S_2=\{2,3\}.
\]

En effet, si un stopping set contient 0, la règle \(1\to0\) impose 1. S'il contient 1 sans 0, la règle \(\{0,2\}\to1\) impose 2, puis \(3\to2\) impose 3. Le raisonnement symétrique montre qu'il contient alors \(\{2,3\}\). Les deux paires sont elles-mêmes bloquantes et minimales.

Une SCC unique fournit donc un bloc grossier \(\{0,1,2,3\}\), alors que les obstructions sont disjointes.

---

## 3. Décomposition canonique fine par cooccurrence

Soit \(\mathcal S_{\min}\) la famille des stopping sets minimaux. Posons

\[
V^*=\bigcup_{S\in\mathcal S_{\min}}S.
\]

Définissons le **graphe de cooccurrence des obstructions** \(J_{\mathcal R}\) sur \(V^*\) : deux variables distinctes \(u,v\) sont adjacentes lorsqu'il existe un stopping set minimal \(S\) contenant simultanément \(u\) et \(v\).

Notons \(C_1,\ldots,C_t\) ses composantes connexes et

\[
\mathcal S_i=\{S\in\mathcal S_{\min}:S\subseteq C_i\}.
\]

### Théorème 2 — Factorisation fine des générateurs minimaux

La famille des générateurs minimaux est le produit cartésien des familles locales de transversaux minimaux :

\[
\boxed{
\mathcal G_{\min}(\mathcal R)
=
\left\{\bigcup_{i=1}^{t}B_i:
B_i\in\operatorname{Tr}_{\min}(\mathcal S_i)\right\}.
}
\tag{4}
\]

Les variables de \(V\setminus V^*\) n'appartiennent à aucun générateur minimal.

**Preuve.** Chaque stopping set minimal est un clique de \(J_{\mathcal R}\), donc il est contenu dans une unique composante \(C_i\). Les contraintes de transversal se séparent ainsi sur des supports disjoints. Un ensemble rencontre chaque obstruction globale si et seulement si chacune de ses restrictions \(B_i\) rencontre toutes les obstructions de \(\mathcal S_i\). La minimalité globale équivaut à la minimalité dans chaque facteur : un élément redondant dans un facteur est redondant globalement, et inversement un retrait qui laisse une obstruction locale non rencontrée échoue globalement. Enfin, toute variable hors de \(V^*\) ne rencontre aucune obstruction et est donc inutile dans un transversal minimal. \(\square\)

### Théorème 3 — Finesse canonique

La partition \(\{C_1,\ldots,C_t\}\) est la plus fine partition de \(V^*\) telle que chaque stopping set minimal soit inclus dans une seule partie.

**Preuve.** Toute obstruction lie toutes ses variables dans une même partie de toute partition admissible. Par transitivité le long des arêtes de cooccurrence, chaque composante \(C_i\) doit être contenue dans une seule partie. Réciproquement, par définition, chaque obstruction est contenue dans une composante. \(\square\)

La finesse est canonique **une fois la famille des obstructions minimales disponible**. Leur énumération ne peut pas être supposée polynomiale en général : des résultats récents sur l'énumération des coatoms/stopping sets de Horn établissent de fortes barrières de complexité même sous des restrictions de rang et de fréquence.

---

## 4. Tolérance aux pannes adversariales

Soit \(r\ge0\). Une graine \(B\) est *\(r\)-résiliente* lorsque

\[
\operatorname{cl}(B\setminus F)=V
\quad\text{pour tout }F\subseteq B,\ |F|\le r.
\]

### Théorème 4 — Critère de transversal multiple

\[
\boxed{
B\text{ est }r\text{-résiliente}
\iff
|B\cap S|\ge r+1
\quad\forall S\in\mathcal S_{\min}.
}
\tag{5}
\]

**Preuve.** Si une obstruction \(S\) est rencontrée par \(B\) en au plus \(r\) éléments, l'adversaire supprime tous ces éléments et laisse une obstruction intacte. Réciproquement, si chaque obstruction contient au moins \(r+1\) éléments de \(B\), la suppression d'au plus \(r\) éléments ne peut la vider ; le critère (2) assure alors la génération. \(\square\)

C'est exactement une condition de transversal multiple. Grâce à (4), les familles de graines \(r\)-résilientes se factorisent sur les \(C_i\). Le coût minimal résilient est additif :

\[
\operatorname{OPT}^{(r)}_w
=\sum_i\min\left\{w(B_i):
|B_i\cap S|\ge r+1\ \forall S\in\mathcal S_i\right\}.
\]

Si une obstruction minimale a taille au plus \(r\), aucun ensemble initial ne peut être \(r\)-résilient.

---

## 5. Fiabilité sous défaillances indépendantes

Supposons que chaque variable sélectionnée \(v\in B\) échoue indépendamment avec probabilité \(q_v\). Après les défaillances, on conserve un sous-ensemble aléatoire \(B'\subseteq B\). On cherche la probabilité

\[
R(B)=\Pr[\operatorname{cl}(B')=V].
\]

Pour une composante \(C_i\), définissons sa fiabilité locale pour une sélection \(A\subseteq C_i\) par

\[
R_i(A)=
\sum_{\substack{T\subseteq A\\T\cap S\ne\varnothing\;\forall S\in\mathcal S_i}}
\prod_{v\in T}(1-q_v)
\prod_{v\in A\setminus T}q_v.
\tag{6}
\]

Le sous-ensemble \(T\) représente les éléments qui survivent.

### Théorème 5 — Factorisation de la fiabilité

Pour tout choix initial \(B\), en posant \(B_i=B\cap C_i\),

\[
\boxed{R(B)=\prod_{i=1}^{t}R_i(B_i).}
\tag{7}
\]

**Preuve.** Par (2) et (4), la reconstruction réussit si et seulement si, dans chaque composante, les éléments survivants rencontrent toutes les obstructions locales. Les composantes ont des supports disjoints ; les variables de défaillance sont indépendantes. Les événements locaux sont donc indépendants, d'où le produit. \(\square\)

Cette égalité est exacte pour les défaillances indépendantes. En présence de défaillances corrélées entre composantes, la factorisation probabiliste peut échouer même si la factorisation déterministe des obstructions reste vraie.

---

## 6. Optimisation exacte sous budget

Supposons un coût entier strictement positif \(c_v\) pour inspecter initialement la variable \(v\), et un budget total \(C\). On cherche

\[
\max_{B\subseteq V,\ \sum_{v\in B}c_v\le C}R(B).
\tag{8}
\]

Pour chaque composante, énumérer les choix locaux \(A\subseteq C_i\), calculer leur coût \(c_i(A)\) et leur fiabilité \(R_i(A)\), puis ne conserver à coût égal que la fiabilité maximale.

Définissons \(D_i(c)\) comme la meilleure fiabilité produit obtenue sur les \(i\) premières composantes avec un coût total exactement \(c\). Alors

\[
D_0(0)=1,
\]

et

\[
\boxed{
D_i(c)=\max_{A\subseteq C_i,\,c_i(A)\le c}
D_{i-1}(c-c_i(A))R_i(A).
}
\tag{9}
\]

La réponse est \(\max_{0\le c\le C}D_t(c)\), avec reconstruction des décisions locales.

Si les probabilités sont rationnelles, les calculs peuvent être réalisés exactement avec des fractions. Posons \(\kappa_0=\max_j|K_j|\), où \(K_j\) parcourt les noyaux terminaux SCC grossiers, et \(\lambda=\max_i|C_i|\), où \(C_i\) parcourt les facteurs fins de cooccurrence. Cette distinction est importante : le prototype énumère d'abord les stopping sets minimaux dans chaque noyau grossier, avant de calculer les composantes fines.

La phase d'énumération des obstructions est donc exponentielle en \(\kappa_0\) (au plus \(O(2^{\kappa_0}\,\mathrm{poly}(n,m))\) avec le test direct de chaque sous-ensemble). Une fois les facteurs fins connus, la préparation des fiabilités locales parcourt au plus

\[
\sum_i\sum_{A\subseteq C_i}2^{|A|}=O(t\,3^\lambda)
\]

sous-ensembles « sélection/survie », à un facteur polynomial de vérification des obstructions près. La programmation dynamique est en \(O(C\sum_i2^{|C_i|})\) transitions au plus. On obtient donc un algorithme exact FPT en le couple \((\kappa_0,\lambda)\) et pseudo-polynomial en le budget \(C\). En pratique \(\lambda\leq\kappa_0\), mais la distinction identifie deux coûts différents : découverte des obstructions, puis optimisation probabiliste sur leurs supports. Sans borne sur \(\kappa_0\), l'énumération générale des obstructions reste difficile.

---

## 7. Expériences

### 7.1 Exemple à quatre variables : une SCC, deux facteurs

Pour le système (3), le graphe brut de dépendance est une seule SCC. Les stopping sets minimaux sont néanmoins \(\{0,1\}\) et \(\{2,3\}\). Le graphe de cooccurrence donne deux composantes \(C_1=\{0,1\}\), \(C_2=\{2,3\}\). Il y a quatre générateurs minimaux, obtenus en choisissant une variable par paire.

Pour les probabilités de panne

\[
(q_0,q_1,q_2,q_3)=(0.1,0.2,0.25,0.1)
\]

et un coût unitaire, avec budget \(C=3\), le solveur choisit \(B=\{0,1,3\}\). Sa fiabilité vaut exactement

\[
(1-q_0q_1)(1-q_3)=0.98\times0.9=\frac{441}{500}=0.882.
\]

### 7.2 Famille de 1000 facteurs

Pour chaque \(i=1,\ldots,1000\), prendre deux variables \(a_i,b_i\) et les règles

\[
a_i\to b_i,\qquad b_i\to a_i.
\]

Les stopping sets minimaux sont les 1000 paires \(\{a_i,b_i\}\). Il y a exactement \(2^{1000}\) générateurs minimaux (un choix par paire). Une résilience à une panne impose de sélectionner les deux variables de chaque paire, donc l'unique graine 1-résiliente est l'ensemble des 2000 variables.

Supposons maintenant une probabilité de panne de 0.1 pour chaque variable, un coût unitaire et un budget de 1500. L'optimum sélectionne une variable par paire et ajoute une seconde variable dans 500 paires. La fiabilité exacte est

\[
(0.9)^{500}(0.99)^{500}\approx 8.6866439003\times10^{-26}.
\]

L'algorithme générique a retrouvé cette valeur exacte en environ 22.24 secondes dans l'environnement de test. La décomposition seule a pris environ 0.23 seconde et la construction de la graine 1-résiliente environ 0.17 seconde. Ces temps sont indicatifs et dépendants de la machine.

### 7.3 Validation différentielle

Le paquet contient :

- 8 000 systèmes normalisés à trois variables, énumérés exhaustivement (20 familles antichaînes de prémisses par conclusion, soit \(20^3\) systèmes) ; les stopping sets minimaux et la famille des générateurs factorisés sont comparés à la force brute ;
- 560 systèmes Horn aléatoires de 1 à 7 variables pour la décomposition des obstructions et des générateurs ;
- 210 systèmes aléatoires pondérés comparés pour le coût optimal, le nombre de générateurs et les marginales ;
- 175 problèmes de sélection probabiliste budgétée comparés à l'énumération globale ;
- 125 systèmes supplémentaires testés aux niveaux de résilience \(r=0\) et \(r=1\) ;
- 11 tests unitaires automatisés.

Ces vérifications valident le prototype sur ces instances ; elles ne remplacent pas les preuves.

---

## 8. Positionnement bibliographique et limites

La décomposition des clés candidates par graphes d'attributs et composantes fortement connexes est déjà explicitement présente chez Saiedian et Spencer (1996), qui construisent des restrictions/contractions et combinent les clés locales. Il serait incorrect de présenter cette seule idée comme nouvelle.

Les stopping sets sont les compléments des modèles de certaines fonctions Horn hypergraphiques ; Zhu (2026) étudie l'énumération des coatoms et montre des barrières fortes : l'énumération générale n'est pas output-polynomiale sauf si \(P=NP\), même avec des restrictions fortes de rang/fréquence. Cela justifie de conserver un paramètre de taille des noyaux terminaux et de ne pas promettre un algorithme polynomial général.

Les transversaux multiples sont un objet classique de la théorie des hypergraphes. Le critère (5) est donc une traduction directe de la tolérance à \(r\) pertes dans le langage des stopping sets. La fiabilité des systèmes cohérents à partir de coupes minimales est également classique. La présente note relie ces objets au problème de reconstruction Horn factorisé et donne un solveur budgété exact sous une borne sur la taille des facteurs.

**Ce qui est démontré ici :** les factorisations et critères déterministes, l'identité de fiabilité sous indépendance, la récurrence de programmation dynamique et les comparaisons expérimentales reportées.

**Ce qui n'est pas revendiqué :** une preuve de nouveauté académique mondiale, une complexité polynomiale pour les noyaux arbitraires, ou une factorisation probabiliste sous défaillances corrélées.

### Références principales

1. H. Saiedian, T. Spencer, “An Efficient Algorithm to Compute the Candidate Keys of a Relational Database Schema”, *The Computer Journal* 39(2), 124–132, 1996. DOI: 10.1093/comjnl/39.2.124.
2. K. Bérczi, E. Boros, K. Makino, “Hypergraph Horn Functions”, *SIAM Journal on Discrete Mathematics* 38(2), 1417–1437, 2024. DOI: 10.1137/23M1569162.
3. J. Zhu, “Coatom Enumeration in Hypergraph Horn Functions: Rank-Three Representations of Horn Model Posets”, arXiv:2608.06820, 2026.
4. E. Boros, V. Gurvich, L. Khachiyan, K. Makino, “Dual-Bounded Generating Problems: Partial and Multiple Transversals of a Hypergraph”, *SIAM Journal on Computing* 30, 2036–2050, 2001. DOI: 10.1137/S0097539700370072.
5. J. Demetrovics, G. O. H. Katona, D. Miklós, “Error-Correcting Keys in Relational Databases”, FoIKS 2000, LNCS 1762, 88–93, 2000. DOI: 10.1007/3-540-46564-2_6.

---

## 9. Reproduction

Depuis la racine du paquet :

```bash
python -m unittest discover -s tests -v
python experiments/exhaustive_three_variables.py
python experiments/experiment_scc_refinement.py
python experiments/experiment_large_reliability.py
```

Dépendances : Python 3.10+ uniquement.


---

## 8. Nouvelle caractérisation : minimalité par hyper-reachabilité interne

Cette section formalise un résultat dérivé sans recours à une recherche extérieure.

Soit un ensemble non vide `S` qui est un stopping set. Pour chaque règle `P -> q`
avec `q in S`, considérons sa prémisse projetée `T = P intersect S`.
La propriété de stopping assure `T != empty`.
On définit l'opérateur d'expansion interne :

\[
\Psi_S(X)=X\cup\{q\in S:\exists(P\to q),\ P\cap S\subseteq X\}.
\]

Comme les prémisses projetées sont non vides, une règle ne s'active que lorsque
chacun de ses prédécesseurs internes est déjà atteint. C'est la fermeture de
propagation du système de règles projeté sur `S`.

### Théorème 6 — Caractérisation par génération depuis chaque singleton

Pour tout stopping set non vide `S`, les propositions suivantes sont équivalentes :

1. `S` est minimal par inclusion parmi les stopping sets non vides ;
2. pour tout `x in S`, la fermeture de `{x}` sous les règles projetées sur `S`
   est exactement `S` ;
3. tout sous-ensemble non vide propre `X` de `S` possède une règle de sortie :

\[
\exists(P\to q),\quad q\in S\setminus X,\qquad
\varnothing\ne P\cap S\subseteq X.
\]

**Preuve de 1 => 2.** Fixons `x in S` et notons `R` la fermeture interne de `{x}`.
Si `R` est propre, posons `T=S\\R`. Comme `S` est stopping, toute règle concluant
un élément de `T` a une prémisse qui rencontre `S`. Si cette intersection était
contenue dans `R`, la règle aurait activé sa conclusion lors de la fermeture
interne, contradiction. Toute règle concluant dans `T` rencontre donc `T`, et
`T` est un stopping set non vide strictement inclus dans `S`, contradiction.

**Preuve de 2 => 1.** Supposons qu'il existe un stopping set non vide `T` strictement
inclus dans `S`. Pour tout `x in S\\T`, la fermeture interne de `{x}` reste dans
`S\\T` : une règle concluant dans `T` doit avoir une prémisse qui rencontre `T`,
car `T` est stopping, et ne peut donc pas s'activer à partir de `S\\T` seulement.
La fermeture de `{x}` ne peut donc être `S`, contradiction.

L'équivalence avec 3 est la reformulation de l'absence de sous-ensemble propre
fixe de `Psi_S`.

### Conséquence algorithmique — certificat compact de minimalité

Pour chaque racine `x in S`, on peut fournir un ordre d'activation des autres
éléments de `S`, avec pour chaque élément la règle dont la prémisse projetée
est entièrement incluse dans l'ensemble déjà atteint. Vérifier ces ordres et
vérifier que `S` est stopping certifie la minimalité.
Le vérificateur n'a pas besoin d'examiner les `2^|S|` sous-ensembles de `S`.

Le prototype est implémenté par :

- `minimal_stopping_certificate` ;
- `verify_minimal_stopping_certificate`.

La construction et la vérification utilisent une propagation par compteurs sur
les règles projetées. Pour chaque racine, le coût est linéaire en la taille de
l'incidence projetée ; répété pour chaque racine, il est polynomial.

### Validation différentielle

- 8 000 systèmes normalisés à trois variables ;
- 56 000 sous-ensembles non vides comparés à la définition exhaustive ;
- 1 250 systèmes aléatoires de 4 à 8 variables ;
- 122 750 sous-ensembles supplémentaires comparés par force brute.

Les deux campagnes donnent une concordance exacte. Ces validations ne remplacent
pas la preuve ci-dessus, mais contrôlent l'implémentation et le certificat.

### Exemple important : les singletons retirés ne suffisent pas

Avec les règles `0 -> 1`, `1 -> 0`, `2 -> 3`, `3 -> 2`, l'ensemble
`S={0,1,2,3}` est stopping. Aucun des quatre ensembles `S\\{v}` n'est stopping,
mais `S` n'est pas minimal, car `{0,1}` et `{2,3}` sont des stopping sets propres.
La condition correcte est la génération interne depuis **chaque** singleton,
non le simple test des retraits unitaires.

### Correction de normalisation

Une règle `P -> q` avec `q in P` est tautologique. Elle n'affecte ni la fermeture
ni les stopping sets, mais son arc syntaxique `q -> q` peut artificiellement
perturber une analyse SCC. La fonction `_minimal_rules` l'élimine désormais avant
la construction du graphe de dépendance.

### Tentative réfutée : test de cooccurrence par deux témoins

Une tentative consistait à déduire que deux variables `u,v` coexistent dans une
obstruction minimale dès qu'un stopping set `S` vérifie que `S\\{u}` et
`S\\{v}` ne sont pas stopping. C'est faux parce que les stopping sets sont
fermés par union, mais **pas** par sur-ensemble arbitraire. Un stopping set propre
peut éviter `u` ou `v` sans que le retrait d'un seul élément de `S` soit stopping.
Le contre-exemple précédent à deux paires disjointes réfute cette règle.
Cette piste est conservée comme tentative abandonnée, afin d'éviter de la
réintroduire ultérieurement.
