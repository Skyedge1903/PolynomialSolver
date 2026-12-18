# Note de recherche — Oracle d'obstructions, recherche exacte et robustesse

**Version : 7 décembre 2026**  
**Méthode : aucun accès au web ; raisonnement à partir du modèle Horn et des outils du dépôt.**

## Résumé

On étudie un système fini de règles définies de Horn

\[
P\to q,\qquad P\subseteq V,\ q\in V.
\]

Une graine \(B\subseteq V\) est génératrice si sa fermeture Horn vaut \(V\). Les ensembles bloquants (stopping sets) sont les ensembles non vides \(S\) tels que

\[
q\in S,\ (P\to q)\quad\Longrightarrow\quad P\cap S\ne\varnothing.
\]

Une graine génère \(V\) si et seulement si elle rencontre tous les stopping sets, donc tous les stopping sets minimaux.

La nouvelle pièce algorithmique de cette note est un **oracle polynomial qui, pour toute graine incomplète, construit un stopping set minimal disjoint de sa fermeture**. Cet oracle n'énumère pas la famille des obstructions. Il conduit à un branch-and-bound exact, à une borne FPT lorsque les obstructions minimales sont petites, et à une extension exacte pour la tolérance aux pertes.

---

## 1. Lemme de construction d'un co-atome

### Lemme 1

Soit \(C\subsetneq V\) un ensemble fermé pour la fermeture Horn. Il existe un ensemble fermé maximal propre \(C^*\) contenant \(C\), que l'on peut construire en au plus \(|V|\) tests de fermeture.

### Construction

On fixe un ordre \(v_1,\ldots,v_n\) des variables et on initialise \(C_0=C\). À l'étape \(i\) :

- si \(v_i\in C_{i-1}\), on ne fait rien ;
- sinon, on calcule \(D_i=\operatorname{cl}(C_{i-1}\cup\{v_i\})\) ;
- si \(D_i\ne V\), on pose \(C_i=D_i\) ;
- si \(D_i=V\), on conserve \(C_i=C_{i-1}\).

À la fin, on pose \(C^*=C_n\).

### Preuve

Chaque \(C_i\) est fermé et propre. Si \(v_i\notin C^*\), il a été rejeté à une étape où

\[
\operatorname{cl}(C_{i-1}\cup\{v_i\})=V.
\]

Comme \(C_{i-1}\subseteq C^*\), la monotonie de la fermeture donne

\[
\operatorname{cl}(C^*\cup\{v_i\})=V.
\]

Supposons qu'il existe un fermé propre \(D\) strictement supérieur à \(C^*\). Prenons \(v\in D\setminus C^*\). Puisque \(D\) est fermé et contient \(C^*\cup\{v\}\), il contient sa fermeture, qui vaut \(V\), contradiction. Donc \(C^*\) est maximal parmi les fermés propres. \(\square\)

### Coût

Une fermeture Horn peut être calculée en \(O(n+m+L)\) opérations, où \(m\) est le nombre de règles et \(L=\sum_r |P_r|\) le nombre total d'incidences prémisse-règle. La construction effectue au plus \(n\) essais, donc coûte au plus

\[
O\bigl(n(n+m+L)\bigr).
\]

L'implémentation utilise un compteur de prémisses et une file d'activation, avec retour arrière pour rejeter un ajout qui compléterait tout l'univers.

---

## 2. Oracle polynomial de stopping set minimal

### Théorème 1 — Oracle d'obstruction

Pour toute graine \(B\) telle que \(\operatorname{cl}(B)\ne V\), on peut construire en temps polynomial un stopping set minimal \(S\) tel que

\[
S\cap\operatorname{cl}(B)=\varnothing.
\]

### Preuve

Posons \(C=\operatorname{cl}(B)\), qui est fermé et propre. Appliquons le lemme 1 pour obtenir un fermé maximal propre \(C^*\supseteq C\). Posons

\[
S=V\setminus C^*.
\]

**Étape 1 : \(S\) est stopping.** Prenons \(q\in S\) et une règle \(P\to q\). Si \(P\cap S=\varnothing\), alors \(P\subseteq C^*\). Comme \(C^*\) est fermé, on aurait \(q\in C^*\), contradiction. Donc \(P\cap S\ne\varnothing\).

**Étape 2 : \(S\) est minimal.** Si un stopping set non vide \(T\subsetneq S\) existait, son complément \(V\setminus T\) serait un fermé propre strictement supérieur à \(C^*\), contradiction avec la maximalité de \(C^*\).

**Étape 3 : disjonction.** Comme \(C\subseteq C^*\), on a \(S\cap C=\varnothing\), donc \(S\cap B=\varnothing\). \(\square\)

### Interprétation

L'oracle transforme un candidat non générateur en une contrainte violée

\[
\sum_{v\in S}x_v\ge 1,
\]

où \(S\) est une obstruction minimale certifiée. Il n'est pas nécessaire de pré-calculer toutes les obstructions.

---

## 3. Branch-and-bound exact sans énumération préalable des obstructions

On cherche une graine de poids minimal, avec des poids strictement positifs \(w_v\).

À un nœud de recherche, on dispose :

- d'une graine partielle \(B\) ;
- d'un ensemble \(F\) de variables interdites par les choix de branche précédents.

Si \(B\) ne génère pas \(V\), l'oracle renvoie un stopping set minimal \(S\) disjoint de \(B\). Toute extension génératrice de \(B\) doit donc choisir au moins un élément de \(S\setminus F\).

On ordonne \(A=S\setminus F=\{v_1,\ldots,v_t\}\), puis on crée les branches

\[
B_i=B\cup\{v_i\},\qquad F_i=F\cup\{v_1,\ldots,v_{i-1}\}.
\]

Cette partition est exhaustive et sans recouvrement : toute extension qui frappe \(A\) possède un premier élément sélectionné \(v_i\).

### Borne inférieure par packing

Tout stopping set connu \(S_j\) non encore frappé impose de sélectionner un élément dans \(S_j\setminus F\). Si les résidus \(A_1,\ldots,A_t\) sont deux à deux disjoints, toute extension paie au moins

\[
\sum_{j=1}^t\min_{v\in A_j}w_v.
\]

Cette somme fournit une borne inférieure valide. Le prototype construit gloutonnement un packing disjoint parmi les obstructions déjà découvertes.

### Théorème 2 — Exactitude

Le branch-and-bound décrit ci-dessus retourne une graine de poids minimal.

**Preuve.** Chaque branche couvre exactement les extensions qui choisissent un premier élément donné de l'obstruction courante. Les seules éliminations sont :

1. le coût courant atteint déjà le coût de la meilleure solution connue, les poids étant strictement positifs ;
2. une obstruction n'a aucun élément encore autorisé ;
3. une borne inférieure valide atteint ou dépasse la meilleure solution.

Aucune solution strictement meilleure ne peut être écartée. Lorsque la recherche se termine, la meilleure solution connue est donc optimale. \(\square\)

---

## 4. Garantie FPT par taille des obstructions

Notons

\[
\sigma(H)=\max\{|S|:S\text{ stopping minimal}\}.
\]

On considère la décision : « existe-t-il une graine de cardinalité au plus \(k\) ? ».

### Théorème 3 — Borne paramétrée

Si toutes les obstructions minimales ont une taille au plus \(\sigma\), la recherche par obstruction a au plus \(\sigma\) branches par niveau et une profondeur au plus \(k\). Sa complexité est donc

\[
\boxed{O\left(\sigma^k\,\operatorname{poly}(n,m,L)\right).}
\]

C'est un algorithme FPT dans le paramètre combiné \((k,\sigma)\), et polynomial en la taille de l'instance lorsque \(k\) et \(\sigma\) sont fixés.

Pour des poids entiers strictement positifs et un budget \(W\), la profondeur est au plus \(\lfloor W/w_{\min}\rfloor\), ce qui donne la borne analogue

\[
O\left(\sigma^{\lfloor W/w_{\min}\rfloor}\,\operatorname{poly}(n,m,L)\right).
\]

**Limite.** Si \(\sigma\) croît avec \(n\), la borne ne rend pas le problème polynomial en général. L'algorithme reste exponentiel dans le pire cas.

---

## 5. Extension : graines résistantes à \(r\) pertes arbitraires

Une graine \(B\) résiste à \(r\) défaillances si

\[
\operatorname{cl}(B\setminus F)=V
\quad\text{pour tout }F\subseteq B,\ |F|\le r.
\]

### Lemme 2 — Critère obstructionnel

\[
\boxed{B\text{ résiste à }r\text{ pertes}
\iff
|B\cap S|\ge r+1\quad\forall S\text{ stopping minimal}.}
\]

**Preuve.** Si \(|B\cap S|\le r\), supprimer tous les éléments de \(B\cap S\) laisse une graine disjointe de \(S\), donc non génératrice. Réciproquement, si un ensemble de pertes \(F\) laisse une graine non génératrice, l'oracle du théorème 1 appliqué à \(B\setminus F\) fournit un stopping set minimal \(S\) disjoint de cette fermeture. Comme \(S\cap B\subseteq F\), on a \(|B\cap S|\le r\). \(\square\)

### Algorithme robuste par déficits

Si \(B\) n'est pas robuste, on trouve un ensemble de pertes \(F\), \(|F|\le r\), tel que \(B\setminus F\) ne génère pas \(V\). L'oracle renvoie un stopping minimal \(S\) disjoint de \(\operatorname{cl}(B\setminus F)\). Alors

\[
t=|B\cap S|\le r.
\]

Toute extension robuste doit ajouter au moins

\[
d=r+1-t
\]

nouveaux éléments de \(S\setminus B\). On branche sur les \(d\)-sous-ensembles de \(S\setminus B\). Toute solution robuste est couverte par au moins une branche.

Le prototype `minimum_cardinality_robust_generator` implémente cette recherche et un majorant glouton obtenu en réparant successivement les obstructions trouvées.

Pour une taille d'obstruction au plus \(\sigma\), un budget de cardinalité \(k\) et un paramètre de pertes \(r\), la borne grossière obtenue est

\[
O\left(2^{\sigma k}\,k^r\,\operatorname{poly}(n,m,L)\right),
\]

car le nombre de branches à un nœud est au plus \(2^\sigma\), la profondeur au plus \(k\), et le contrôle de robustesse peut examiner au plus \(O(k^r)\) ensembles de pertes. Cette borne est volontairement non optimisée.

---

## 6. Expériences reproductibles

### Exhaustif sur trois variables

Le script `experiments/experiment_obstruction_oracle.py` teste :

- 8 000 systèmes normalisés à trois variables ;
- 64 000 requêtes (les huit graines possibles par système) ;
- pour chaque graine non génératrice, extraction d'une obstruction, disjonction avec la fermeture et vérification indépendante de la minimalité ;
- résolution pondérée comparée à la force brute.

Tous les cas passent.

### Nombre exponentiel de graines, représentation implicite

On prend \(k\) paires indépendantes avec les règles

\[
a_i\to b_i,\qquad b_i\to a_i.
\]

Les stopping sets minimaux sont les \(k\) paires \(\{a_i,b_i\}\), et les graines minimales choisissent une variable par paire. Leur nombre vaut \(2^k\).

Pour \(k=200\), le solveur a trouvé une graine pondérée optimale en 399 nœuds de recherche, après génération de 200 obstructions, sans énumérer les \(2^{200}\) graines.

### Résilience sur un grand cycle dirigé

Pour le cycle de règles

\[
v_i\to v_{i+1\bmod n},
\]

l'unique obstruction minimale est l'ensemble des \(n\) variables. Une graine d'un élément suffit sans perte ; avec une perte arbitraire, deux éléments suffisent. Pour \(n=1000\), le solveur robuste a renvoyé une graine de taille 2 en un nœud de recherche (environ 1,9 s dans l'environnement de test).

Ces chiffres sont des observations expérimentales, pas des garanties de temps générales.

---

## 7. Limites et statut scientifique

1. La méthode ne supprime pas la difficulté NP générale du problème de graine minimale.
2. Le paramètre \(\sigma\), taille maximale d'une obstruction minimale, peut être aussi grand que \(n\).
3. L'oracle construit une obstruction minimale mais ne trouve pas nécessairement la plus petite obstruction ni celle qui donnera le meilleur branchement.
4. La factorisation complète en facteurs de cooccurrence requiert encore une analyse plus riche ; l'oracle permet de résoudre le problème d'optimisation sans énumérer préalablement toutes les obstructions, mais ne calcule pas directement toute la famille des graines minimales.
5. Aucune priorité bibliographique n'est revendiquée dans cette note. L'utilisateur ayant demandé de ne pas faire de recherche en ligne, la nouveauté académique reste à vérifier séparément.

---

## 8. Pistes consignées

- **Démontrée :** extension gloutonne d'un fermé propre en co-atome.
- **Démontrée :** complément d'un co-atome = stopping set minimal.
- **Démontrée :** oracle polynomial d'obstruction minimale disjointe de la fermeture d'une graine incomplète.
- **Démontrée :** branch-and-bound exact par contraintes d'obstructions générées à la demande.
- **Démontrée :** FPT paramétré par cardinalité de graine et taille maximale des obstructions.
- **Démontrée :** critère de robustesse par multiplicité des intersections avec les obstructions minimales.
- **Implémentée et comparée à la force brute :** recherche pondérée, recherche robuste, oracle d'obstructions.
- **À étudier :** amélioration du choix d'ordre dans l'oracle pour obtenir une obstruction de petite taille.
- **À étudier :** certificats d'optimalité courts pour le branch-and-bound.
- **À étudier :** branch-and-cut avec master LP, et recherche de bornes duales plus fortes.
- **À étudier :** variante pondérée robuste avec coûts d'inspection et coûts de réparation.
- **À étudier :** paramètres alternatifs à \(\sigma\), par exemple largeur d'incidence, taille de SCC terminal, ou taille d'un noyau de dépendances.

---

## 9. Approximation polynomiale par génération paresseuse des obstructions

L'oracle du théorème 1 permet d'exécuter un primal-dual pour le problème de transversal pondéré sans connaître à l'avance toutes les contraintes.

Posons une variable duale `y_S >= 0` pour chaque stopping set minimal et les contraintes duales

\[
\sum_{S\ni v} y_S\le w_v\qquad(v\in V).
\]

L'objectif dual est de maximiser \(\sum_S y_S\). Toute solution duale faisable est une borne inférieure sur le coût optimal d'une graine.

### Algorithme

Initialiser \(B=\varnothing\), les charges \(\ell_v=0\), et la liste duale vide. Tant que \(B\) ne génère pas \(V\) :

1. extraire par l'oracle un stopping set minimal \(S\) disjoint de \(\operatorname{cl}(B)\) ;
2. poser \(\delta=\min_{v\in S}(w_v-\ell_v)\) ;
3. augmenter \(y_S\) de \(\delta\) et chaque \(\ell_v\), \(v\in S\), de \(\delta\) ;
4. ajouter à \(B\) toutes les variables de \(S\) qui viennent d'atteindre leur capacité \(w_v\).

L'étape 4 ajoute au moins une variable. Une obstruction ultérieure est disjointe de \(\operatorname{cl}(B)\), donc elle ne contient aucune variable déjà sélectionnée. L'algorithme s'arrête en au plus \(n=|V|\) itérations d'oracle. Chaque appel à l'oracle coûte \(O(n(n+m+L))\), donc le coût total est \(O(n^2(n+m+L))\) opérations arithmétiques.

### Théorème 4 — Garantie d'approximation et certificat

Soit

\[
\sigma(H)=\max\{|S|:S\text{ stopping minimal}\}.
\]

L'algorithme retourne une graine \(B\), un ensemble fini d'obstructions \(S_1,\ldots,S_t\) et des rationnels \(y_i>0\), tels que

\[
\boxed{w(B)\le \sigma(H)\sum_i y_i\le \sigma(H)\,OPT.}
\]

**Preuve.** À chaque étape, \(\delta\) est choisi comme le slack minimal sur \(S\), donc les charges restent sous les coûts. Au moins une variable sature ; toutes les variables saturées sont sélectionnées. Une variable sélectionnée ne peut apparaître dans aucune obstruction ultérieure, car ces obstructions sont disjointes de la fermeture du seed courant. Sa charge finale vaut donc exactement son coût. Ainsi

\[
w(B)=\sum_{v\in B}\ell_v
=\sum_i y_i |S_i\cap B|
\le \sum_i y_i |S_i|
\le \sigma(H)\sum_i y_i.
\]

Pour toute graine génératrice \(X\), chaque \(S_i\) doit être frappé. La faisabilité duale donne

\[
w(X)\ge\sum_{v\in X}\ell_v
=\sum_i y_i|S_i\cap X|
\ge\sum_i y_i.
\]

En particulier \(OPT\ge\sum_i y_i\). D'où le résultat. \(\square\)

Le facteur global \(\sigma(H)\) n'est pas nécessaire comme entrée de l'algorithme. L'implémentation peut retourner la plus grande obstruction observée, qui n'est qu'une borne inférieure sur \(\sigma(H)\). Pour annoncer un facteur numérique garanti, il faut disposer d'une borne supérieure certifiée, par exemple une borne structurelle \(\bar\sigma\le n\).

### Borne supérieure calculable pour le facteur

Posons d'abord \(F=\operatorname{cl}(\varnothing)\), l'ensemble des faits dérivables sans graine. Construisons le graphe orienté de dépendances \(D_F\) uniquement sur \(V\setminus F\) : on met un arc \(p\to q\) pour chaque règle non tautologique \(P\to q\) avec \(p\in P\setminus F\) et \(q\notin F\).

Toute obstruction minimale \(S\) évite \(F\). Sinon, le premier élément de \(S\) dérivé depuis l'ensemble vide aurait une règle dont aucune prémisse n'appartient à \(S\), ce qui contredirait la condition stopping. Fixons ensuite \(x,q\in S\). L'hyper-reachabilité interne depuis \(x\) fournit un ordre d'activation de \(q\). À sa première activation, une règle \(P\to q\) a toutes ses prémisses internes déjà atteintes. Comme \(S\) est stopping, \(P\cap S\ne\varnothing\). Une prémisse \(p\in P\cap S\) déjà atteinte est distincte de \(q\) et donne l'arc \(p\to q\). Par induction sur l'ordre d'activation, il existe donc un chemin de \(x\) à \(q\) dans \(D_F[S]\). Cela vaut pour tout couple, d'où la forte connexité.

Il en résulte

\[
\boxed{\sigma(H)\le \max\{|C|:C\text{ est une SCC de }D_F\}.}
\]

Cette borne supérieure se calcule en temps linéaire par SCC après le calcul de \(F\). L'implémentation renvoie `sigma_upper_bound` et `approximation_factor_bound`, en plus du maximum d'obstruction observé (qui, lui, n'est qu'une borne inférieure). Le facteur annoncé est donc directement calculable à partir de l'instance, sans connaître toutes les obstructions minimales.

La méthode primal-dual est une technique classique pour le transversal pondéré de rang borné. Le point opérationnel ici est que les contraintes (stopping sets minimaux) sont produites à la demande par l'oracle de fermeture, ce qui évite leur énumération préalable.

---

## 10. Réduction depuis Set Cover : une barrière paramétrée explicite

Considérons une instance de Set Cover avec univers \(U\), famille \(A_1,\ldots,A_m\), chaque élément appartenant à au moins un ensemble, et budget \(k\le m\).

### Réduction pondérée compacte

Créer une variable \(u\) pour chaque élément et une variable \(s_j\) pour chaque ensemble. Ajouter les règles

\[
\{s_j\}\to u\quad (u\in A_j),
\qquad U\to s_j\quad (1\le j\le m).
\]

Attribuer le coût 1 aux variables \(s_j\), et le coût \(m+1\) aux variables \(u\). Une graine de coût au plus \(k\le m\) ne peut donc contenir aucune variable-élément. Elle génère tout le système si et seulement si ses variables-ensembles couvrent \(U\): les sélecteurs choisis dérivent tous les éléments qu'ils couvrent ; si tous les éléments sont connus, chaque règle \(U\to s_j\) dérive tous les sélecteurs. Inversement, tant qu'un élément manque, aucun sélecteur non initial ne peut être dérivé, donc cet élément manquant ne peut pas être produit.

Ainsi, le problème pondéré de décision « existe-t-il une graine de coût au plus \(k\) ? » contient Set Cover comme cas particulier.

### Réduction non pondérée par clones

Pour obtenir également une réduction vers la cardinalité non pondérée, remplacer chaque élément \(u\) par \(M=k+1\) clones \(u^1,\ldots,u^M\). Pour chaque incidence \(u\in A_j\), ajouter

\[
\{s_j\}\to u^a\qquad(1\le a\le M),
\]

et pour chaque sélecteur ajouter la règle

\[
E\to s_j,
\]

où \(E\) est l'ensemble de tous les clones. Sous un budget de graine \(k\), il est impossible d'initialiser les \(k+1\) clones d'un élément non couvert. Aucun sélecteur non initial ne peut être activé avant que tous les clones soient connus. Les sélecteurs initiaux doivent donc former un set cover de taille au plus \(k\). Réciproquement, tout set cover fournit une graine de même taille.

La construction comporte \(O(k\sum_j|A_j|+m)\) règles et \(O(km|U|+k\sum_j|A_j|)\) incidences, car la prémisse globale \(E\) est répétée dans chaque règle \(E\to s_j\). Sa taille est polynomiale et paramétrée par \(k\). Le cas \(k>m\) est trivial et peut être ramené à \(k=m\).

### Obstructions minimales exactes dans la réduction par clones

Pour chaque clone \(u^a\), posons

\[
S_{u,a}=\{u^a\}\cup\{s_j:u\in A_j\}.
\]

Chaque \(S_{u,a}\) est stopping : la règle concluant \(u^a\) est soutenue par chacun de ses sélecteurs couvrants, et la règle concluant un sélecteur rencontre \(S_{u,a}\) en \(u^a\). Tout stopping set non vide contient au moins un clone (sinon une règle \(E\to s_j\) serait violée). Dès qu'il contient \(u^a\), il doit contenir tous les sélecteurs couvrant \(u\). Il contient donc \(S_{u,a}\). Par conséquent, les stopping sets minimaux sont exactement les étoiles \(S_{u,a}\).

Leur taille maximale vaut

\[
\sigma(H)=1+\max_{u\in U}|\{j:u\in A_j\}|,
\]

c'est-à-dire un plus la fréquence maximale d'un élément dans la famille de sets.

**Conséquence paramétrée.** En s'appuyant sur la classification standard de Set Cover comme problème W[2]-complet en le budget \(k\), la réduction montre que le problème de graine Horn ne peut pas être FPT en \(k\) seul, sauf si \(\mathrm{FPT}=\mathrm{W[2]}\). Cela est compatible avec le théorème FPT en \((k,\sigma)\) : dans la réduction, \(\sigma\) correspond à la fréquence maximale des éléments.

---

## 11. Validation complémentaire et statut

Le module `src/horn_seed_search.py` contient désormais :

- l'oracle polynomial d'obstruction minimale ;
- le branch-and-bound pondéré exact ;
- la recherche exacte robuste aux pertes ;
- le primal-dual à génération paresseuse avec certificat rationnel et facteur SCC calculé.

Le script `experiments/experiment_set_cover_and_primal_dual.py` vérifie :

- 100 réductions aléatoires Set Cover contre l'optimum par énumération directe ;
- 100 systèmes Horn pondérés où le certificat dual est vérifié et la borne \(\sigma\)-approximation comparée à l'optimum par force brute ;
- que la taille de la plus grande SCC borne la taille de toute obstruction minimale sur ces instances ;
- un cycle dirigé de 1 000 variables, avec une graine optimale de taille 2 pour une perte arbitraire.

Les tests unitaires comparent aussi le primal-dual à la force brute sur des systèmes de 1 à 7 variables et vérifient les stopping sets minimaux de la réduction Set Cover.

**Statut scientifique.** L'oracle de co-atome, le branch-and-bound, le FPT en \((k,\sigma)\), le critère robuste, la borne SCC sur \(\sigma\) et le certificat primal-dual sont démontrés sous les hypothèses énoncées. La réduction Set Cover est une preuve de difficulté conditionnelle aux classifications paramétrées standard. Le primal-dual borné par \(\sigma\) est un schéma classique du transversal de rang borné ; sa mise en œuvre à l'aide de l'oracle Horn est l'extension algorithmique étudiée ici. Aucune priorité académique n'est revendiquée sans revue bibliographique.

---

## 12. Reproduction

Depuis le dossier `closure_nuclei_research` :

```bash
python -m unittest discover -s tests -v
python experiments/experiment_obstruction_oracle.py
python experiments/experiment_set_cover_and_primal_dual.py
python experiments/experiment_terminal_nucleus_factorization.py
```

Aucune dépendance externe n'est requise pour le moteur et les tests. La suite actuelle comporte 27 tests unitaires. Les mesures de temps sont indicatives et dépendent de la machine. La campagne de factorisation terminale compare 200 familles globales de graines minimales à leur produit local et teste 1 000 noyaux de deux variables, soit 2 000 variables et exactement `2**1000` graines minimales représentées implicitement.
