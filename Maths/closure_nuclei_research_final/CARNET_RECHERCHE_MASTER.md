# Carnet maître de recherche — reconstruction par propagation

**Version : 7 décembre 2026**  
**Consigne de méthode :** à la demande de l'utilisateur, ne pas effectuer de recherches en ligne. Les prochaines étapes doivent reposer sur les définitions, preuves, contre-exemples, calculs locaux et sources déjà présentes dans le dossier. Toute revendication de priorité académique reste donc explicitement non vérifiée.

Ce carnet conserve les pistes, y compris celles réfutées. Il sert de mémoire de recherche pour éviter les répétitions et empêcher qu'une conjecture abandonnée réapparaisse comme un résultat.

---

## A. Origine et reformulation du problème

Le code initial `Dev_wumpus.py` maintenait des scores par case, mais la propriété mathématique importante n'était pas probabiliste : une observation déterministe négative pouvait éliminer une hypothèse parce que celle-ci aurait nécessairement produit un percept.

La généralisation retenue est un système fini de règles définies de Horn :

\[
P\to q,\qquad P\subseteq V,\ q\in V.
\]

Une graine initiale \(B\subseteq V\) est un ensemble de variables connues. Sa fermeture est obtenue en appliquant les règles jusqu'au point fixe. Le problème central est de minimiser le coût de \(B\) sous la condition \(\operatorname{cl}(B)=V\).

Pour un ensemble non vide \(S\subseteq V\), on dit que \(S\) est un **stopping set** si

\[
\forall(q\in S),\ \forall(P\to q),\quad P\cap S\ne\varnothing.
\]

Équivalemment, \(V\setminus S\) est fermé. Une graine génère tout \(V\) si et seulement si elle rencontre tous les stopping sets minimaux.

---

## B. Registre des pistes historiques

### B1. Coloration par matrice laplacienne signless — `original(1).py`

- Matrice reconnue : \(Q=D+A\), laplacienne signless.
- La résolution linéaire sert de score/heuristique de sélection.
- Des contre-exemples montrent que la procédure ne garantit ni optimalité ni toujours une coloration valide.
- **Statut :** piste heuristique, pas de théorème général ; conserver comme expérience distincte.
- **Question ouverte :** peut-on justifier les scores par une relaxation/énergie et établir un ratio d'approximation sur une classe de graphes ?

### B2. Wumpus — `Dev_wumpus.py`

- Les valeurs `0.25` et `1/16` ne sont pas des probabilités postérieures calibrées ; elles servent de marqueurs/indices de compatibilité.
- La règle déterministe d'élimination est correcte : si une hypothèse de danger impose un percept dans chaque voisin, une seule observation négative parmi ces voisins la réfute.
- La mise à zéro globale des scores Wumpus suppose notamment un Wumpus unique et une découverte effective.
- **Statut :** point de départ conceptuel ; module `lib.wumpus2` absent, donc sémantique complète de l'environnement non auditée.
- **Piste conservée :** propagation locale de contraintes, action choisie pour réduire l'incertitude, coût d'exploration.

### B3. Démineur et contraintes de cardinalité

- Variables binaires et contraintes \(\sum_{v\in N(c)}x_v=k_c\).
- Propagation locale, décomposition arborescente, comptage polynomial de mines, calcul des marginales.
- Famille de damiers impairs : reconstruction par frontière, avec une borne candidate sur le nombre de configurations ; la formule générale doit rester distinguée des vérifications finies.
- **Statut :** prototypes et tests ; la tractabilité à treewidth bornée est une technique connue, ne pas la présenter comme une priorité nouvelle.
- **Piste conservée :** paramètres algébriques supplémentaires pour les systèmes de cardinalité structurés.

### B4. Rang, appariements, cycles et peeling hypergraphique

- Pour une matrice d'incidence \(A\), le nombre maximal de forçages ordonnés donne un mineur triangulaire non nul, donc \(m_C\le\operatorname{rank}(A)\le\nu(G)\).
- Le défaut local/algébrique a été borné par un nombre de cycles dans un cadre de matching ; chaque énoncé de cette branche doit être relu avec ses hypothèses exactes avant réutilisation.
- **Statut :** résultats de notes antérieures, conservés mais non centraux dans la nouvelle formalisation Horn.
- **Piste conservée :** comprendre le coût des dépendances circulaires au-delà du nombre cyclomatique brut.

### B5. Hypergraphes pondérés et cactus

- Objectif : choisir les variables à connaître au départ avec coûts non uniformes.
- Programmation dynamique sur l'arbre des blocs d'un graphe d'incidence cactus.
- Le cas non pondéré sur cactus a des précédents déjà identifiés dans l'historique ; l'extension pondérée ne doit pas être déclarée prioritaire sans vérification externe (désormais suspendue à la consigne sans web).
- **Statut :** prototype testé contre force brute sur les petites instances et chaînes longues de cycles.
- **Piste conservée :** DP sur blocs plus généraux, treewidth et décompositions avec états de frontière.

### B6. Fermetures de Horn, stopping sets et graines

Résultats de base établis dans le dossier :

1. \(S\) stopping \(\iff V\setminus S\) fermé.
2. Les graines sont exactement les transversaux des stopping sets minimaux.
3. Les stopping sets sont fermés par **union**, pas par sur-ensemble arbitraire.
4. Tout stopping set minimal est contenu dans une SCC du graphe de dépendance; on peut supprimer les faits (closure vide) et projeter récursivement.
5. Les règles tautologiques \(P\to q\) avec \(q\in P\) ne changent ni fermeture ni stopping sets et doivent être retirées avant une analyse SCC syntaxique : sinon des arcs artificiels peuvent fusionner des noyaux.
6. Après énumération des stopping sets minimaux, leur graphe de cooccurrence fournit la partition disjointe la plus fine qui garde chaque obstruction dans un facteur. La famille des graines minimales se factorise comme un produit cartésien sur ces facteurs.
7. Conséquences : comptage multiplicatif, polynôme générateur des coûts, optimum pondéré additif, graines résilientes (transversaux multiples), fiabilité indépendante factorisée et optimisation sous budget par DP.
8. Les facteurs fins nécessitent actuellement l'énumération des stopping sets dans les noyaux grossiers ; celle-ci peut être exponentielle.

**Statut :** noyau central de la recherche. La factorisation est exacte après calcul des obstructions ; l'élimination de cette phase d'énumération reste le grand verrou algorithmique.

### B7. Classes structurées de fermetures

- **Matroïdes :** dans une fermeture matroïdale, les ensembles générateurs minimaux sont les bases ; avec poids positifs, une base de poids minimal est obtenue par le greedy matroïdal.
- **Géométries convexes :** sous les axiomes usuels (notamment anti-échange et fermeture de l'ensemble vide), les points extrêmes forment l'unique base minimale.
- **Obstructions de taille 2 :** le problème de graine devient vertex cover ; si le graphe d'obstructions est biparti, le poids minimum est calculable par coupe minimale.
- **Cas général :** réduction depuis vertex cover donne la difficulté NP de la graine minimale dans le modèle approprié ; branch-and-bound, LP et approximation sont les voies restantes.
- **Statut :** ces régimes sont des briques établies ou des conséquences classiques dans leurs cadres. Les utiliser comme classes de référence, non comme inventions.

### B8. Fiabilité et placement sous budget

- Pannes adversariales de cardinalité \(r\) : chaque obstruction minimale doit contenir au moins \(r+1\) éléments de la graine.
- Pannes indépendantes : probabilité de reconstruction calculée exactement localement puis multipliée si les facteurs ont des supports disjoints et les pannes sont indépendantes entre variables.
- Budget d'inspection : DP sur les facteurs disjoints.
- Exemple synthétique de 1000 paires de règles indépendantes : \(2^{1000}\) graines minimales représentées par 1000 facteurs locaux.
- **Statut :** identité et algorithme exacts sous les hypothèses indiquées ; les instances synthétiques démontrent la compression structurelle, pas la difficulté d'un problème général.

---

## C. Résultat mathématique nouveau ajouté dans cette version : hyper-reachabilité interne

Pour un stopping set candidat non vide \(S\), projeter chaque règle de conclusion \(q\in S\) sur sa prémisse interne :

\[
T_r=P_r\cap S.
\]

Comme \(S\) est stopping, chaque \(T_r\) est non vide. Définir la fermeture interne

\[
\operatorname{cl}_S(X)=\operatorname{cl}_{\{T_r\to q_r\}}(X),\qquad X\subseteq S.
\]

### Théorème — caractérisation par les singletons

\[
\boxed{
S\text{ est un stopping set minimal}
\iff
S\text{ est stopping et }
\operatorname{cl}_S(\{x\})=S\quad\forall x\in S.
}
\]

Une formulation équivalente est : tout sous-ensemble non vide propre \(X\subsetneq S\) possède une règle de sortie \(T_r\to q_r\) avec \(T_r\subseteq X\) et \(q_r\notin X\).

**Idée de preuve.** Si une fermeture issue de \(x\) reste dans un sous-ensemble propre \(R\), alors le complément \(S\setminus R\) est un stopping set propre. Réciproquement, si \(T\subsetneq S\) est un stopping set, la fermeture interne issue d'un \(x\in S\setminus T\) ne peut entrer dans \(T\), car toute règle qui conclut dans \(T\) doit avoir une prémisse interne qui rencontre \(T\).

### Conséquence : certificat compact

Pour chaque racine \(x\in S\), produire un ordre d'activation de tous les autres sommets, en donnant pour chaque activation une règle dont la prémisse projetée est déjà entièrement atteinte. Avec le contrôle de stopping, ces \(|S|\) ordres certifient la minimalité sans vérifier les \(2^{|S|}\) sous-ensembles.

Lecture équivalente : le treillis des ensembles fermés du système projeté sur `S` ne possède que deux éléments, `empty` et `S`. Le problème « existe-t-il une obstruction minimale contenant u et v ? » admet un certificat polynomial : le candidat `S` et, pour chaque racine, un ordre d'activation. Il est donc dans NP ; aucune NP-difficulté n'est revendiquée.

Implémentation :
- `src/horn_nuclei.py:minimal_stopping_certificate`
- `src/horn_nuclei.py:verify_minimal_stopping_certificate`

Validation reproductible :
- 8 000 systèmes normalisés à 3 variables ; 56 000 sous-ensembles non vides vérifiés par comparaison exhaustive ;
- 1 250 systèmes aléatoires de 4 à 8 variables ; 122 750 sous-ensembles supplémentaires comparés par force brute ;
- 15 tests unitaires réussis, dont vérification d'un certificat altéré.

Ces validations établissent la cohérence de l'implémentation sur les familles testées ; le théorème repose sur la preuve ci-dessus.

---

## D. Corrections et pistes réfutées — à ne pas perdre

### D1. Les stopping sets ne sont pas monotones par inclusion ascendante

Ils sont fermés par union, mais un sur-ensemble arbitraire d'un stopping set n'est pas forcément stopping. Exemple : règles \(\{1\}\to0\) et \(\{2\}\to0\). Les ensembles \(\{1\}\) et \(\{2\}\) sont stopping, leur union aussi, mais \(\{0,1\}\) ne l'est pas (la règle de prémisse \(\{2\}\) échoue).

### D2. Les retraits unitaires ne caractérisent pas la minimalité

Avec les règles \(0\to1,1\to0,2\to3,3\to2\), le grand ensemble \(S=\{0,1,2,3\}\) est stopping et aucun \(S\setminus\{v\}\) ne l'est, mais \(S\) n'est pas minimal : \(\{0,1\}\) et \(\{2,3\}\) sont des stopping sets propres. La caractérisation correcte est la génération interne depuis chaque singleton.

### D3. Tentative de cooccurrence par deux témoins — réfutée

Une tentative voulait reconnaître deux variables \(u,v\) dans un même stopping set minimal en trouvant un stopping set \(S\) tel que \(S\setminus\{u\}\) et \(S\setminus\{v\}\) échouent. C'est faux en raison de D1 : un stopping sous-ensemble peut éviter l'une des variables sans que le retrait unitaire correspondant soit stopping.

### D4. Règles tautologiques et SCC artificielles

Une règle \(P\to q\) avec \(q\in P\) est tautologique. Elle doit être supprimée avant le graphe de dépendance ; sinon elle peut laisser des boucles syntaxiques trompeuses. `_minimal_rules` effectue désormais cette suppression puis l'élimination des prémisses dominées.

---

## E. État de validation courant

Dernière exécution locale :

- 15 tests unitaires réussis ;
- 8 000 systèmes normalisés à 3 variables comparés pour la factorisation ;
- 56 000 sous-ensembles vérifiés pour le certificat d'hyper-reachabilité ;
- 1 250 systèmes aléatoires de 4 à 8 variables et 122 750 sous-ensembles vérifiés ;
- les résultats et graines aléatoires sont conservés dans `closure_nuclei_research/results/`.

Reproduction :

```bash
cd closure_nuclei_research
python -m unittest discover -s tests -v
python experiments/exhaustive_three_variables.py
python experiments/verify_minimality_hyperreachability.py
python experiments/verify_minimality_random.py
```

---

## F. Questions ouvertes prioritaires

1. **Décomposition directe sans énumérer tous les stopping sets minimaux.** Le graphe de cooccurrence est canonique mais son calcul est actuellement fondé sur l'énumération. Chercher un algorithme depuis les règles seules, ou démontrer une barrière précise.
2. **Cooccurrence sans énumération.** Le test « existe-t-il un stopping minimal contenant u et v ? » est dans NP via le certificat hyper-reachability. Chercher s'il admet un algorithme polynomial sous une condition structurelle, ou établir une réduction de difficulté.
3. **Énumération avec délai polynomial.** Utiliser les certificats hyper-reachability pour concevoir une exploration par extension/réduction des candidats et mesurer le délai entre deux obstructions.
3. **Hypergraphes presque acycliques.** Développer une DP par treewidth/incidence, largeur de prémisse ou nombre cyclomatique, sans confondre ces paramètres.
4. **Fiabilité corrélée.** Remplacer l'indépendance par un graphe de dépendance des pannes et utiliser une décomposition de facteurs.
5. **Optimisation multiobjectif.** Coût initial, robustesse adversariale, fiabilité, latence de propagation et coût des capteurs.
6. **Classes de fermeture.** Chercher une caractérisation algébrique plus large que matroïdes/convexités où le générateur minimal est unique ou se calcule par greedy.
7. **Lien algèbre-combinatoire.** Revoir le rang, les matchings ordonnés et les cycles uniquement après avoir fixé précisément le modèle de règles et ses projections.
8. **Originalité bibliographique.** Non vérifiée dans cette phase conformément à la consigne sans web. Toute revendication de nouveauté doit rester provisoire.

---

## G. Règle de conduite pour la suite

- Ne pas effectuer de recherche en ligne sans nouvelle demande explicite.
- Toujours ajouter chaque piste à ce carnet avec un statut : démontrée, testée, conjecturée, réfutée, connue d'après les sources déjà lues, ou à vérifier.
- Pour chaque nouveau théorème : écrire les hypothèses exactes, la preuve, un contre-exemple aux variantes trop fortes, et un test différentiel.
- Garder les anciennes versions des notes et projets ; le présent carnet est le registre maître, pas un remplacement de l'historique.

### D5. Défaut d'implémentation initial dans le certificat hyper-reachability

La première version du compteur de règles décrémentait les prémisses contenant la racine une fois lors de l'initialisation, puis une seconde fois lorsque la racine était traitée dans la file. Un contre-exemple à trois variables l'a détecté : règles `{2}->1` et `{1,2}->2`, candidat `S={1,2}`. Le certificat erroné prétendait atteindre les deux sommets depuis chacun des deux singletons, alors que `{2}` est un stopping set propre. La correction consiste à traiter la racine uniquement par la boucle de file, sans décrément initial séparé. La campagne exhaustive 8 000 × 7 et les tests aléatoires ont été exécutés après cette correction.

---

# H. Oracle d'obstruction, complexité paramétrée et primal-dual à génération paresseuse — 7 décembre 2026

Cette section prolonge le modèle général de fermeture Horn. Aucun accès au web n'a été utilisé pour cette étape, conformément à la consigne de recherche.

## H1. Oracle polynomial de stopping set minimal disjoint d'une graine incomplète

Pour une graine \(B\) telle que \(\operatorname{cl}(B)\ne V\), poser \(C=\operatorname{cl}(B)\). Étendre \(C\) en un fermé maximal propre \(C^*\) par un passage sur les variables : ajouter \(v\) si \(\operatorname{cl}(C\cup\{v\})\ne V\), sinon le rejeter. La monotonie de la fermeture garantit qu'une variable rejetée ne pourra plus être ajoutée après des extensions ultérieures. À la fin, \(C^*\) est maximal parmi les fermés propres.

Alors \(S=V\setminus C^*\) est un stopping set minimal, disjoint de \(\operatorname{cl}(B)\). Le complément d'un co-atome est une obstruction minimale. L'algorithme effectue au plus \(n\) essais de fermeture, donc il est polynomial ; l'implémentation rollback est dans `src/horn_seed_search.py`.

**Importance :** on peut trouver une contrainte minimale violée à la demande sans énumérer toutes les obstructions minimales du système.

## H2. Recherche exacte et FPT en taille des obstructions

Tout générateur doit frapper l'obstruction \(S\) renvoyée par l'oracle. Le branch-and-bound partitionne les extensions possibles par leur premier élément sélectionné dans \(S\), et utilise un packing de résidus d'obstructions deux à deux disjoints pour produire une borne inférieure.

Soit \(\sigma(H)\) la taille maximale d'un stopping set minimal. La décision « existe-t-il un générateur de cardinalité au plus \(k\) ? » se résout en

\[
O(\sigma(H)^k\operatorname{poly}(n,m,L)).
\]

C'est FPT en \((k,\sigma)\), pas FPT en \(k\) seul. La variante pondérée à budget entier \(W\) a une profondeur au plus \(\lfloor W/w_{\min}\rfloor\).

## H3. Robustesse à des pertes adversariales

Critère exact : une graine \(B\) résiste à \(r\) pertes arbitraires si et seulement si

\[
|B\cap S|\ge r+1
\quad\text{pour chaque stopping set minimal }S.
\]

La recherche robuste branche sur le déficit \(r+1-|B\cap S|\) d'une obstruction trouvée après une défaillance témoin. La méthode est exacte, mais sa borne grossière en nombre de branches est exponentielle en \(\sigma k\) et elle vérifie les ensembles de pertes de taille au plus \(r\).

## H4. Approximation primal-dual avec contraintes paresseuses

Le problème de graine pondérée est un transversal pondéré de la famille implicite des stopping sets minimaux. L'algorithme primal-dual initialise les charges \(\ell_v=0\). À chaque obstruction \(S\) disjointe de la fermeture du seed courant, il augmente une variable duale \(y_S\) de

\[
\delta=\min_{v\in S}(w_v-\ell_v),
\]

puis sélectionne toutes les variables de \(S\) saturées. Chaque itération sélectionne au moins une variable ; il y a donc au plus \(n\) appels à l'oracle.

Le dual est

\[
\max\sum_S y_S\quad\text{s.c.}\quad\sum_{S\ni v}y_S\le w_v,\ y_S\ge0.
\]

Le certificat rationnel retourné vérifie ces contraintes. Si \(\sigma(H)\) est la taille maximale d'une obstruction minimale, alors

\[
w(B)\le\sigma(H)\sum_S y_S\le\sigma(H)OPT.
\]

Complexité actuelle : \(O(n^2(n+m+L))\) opérations arithmétiques, outre la taille des entiers/rationnels.

## H5. Nouvelle borne calculable pour le facteur d'approximation

Construire le digraphe de dépendance \(D\) avec l'arc \(p\to q\) pour chaque règle non tautologique \(P\to q\) et chaque \(p\in P\). L'hyper-reachabilité interne d'un stopping set minimal montre que tous ses sommets sont mutuellement accessibles dans \(D[S]\). Ainsi chaque obstruction minimale est incluse dans une SCC.

Donc

\[
\boxed{\sigma(H)\le \max_C |C|.}
\]

Le membre de droite se calcule linéairement par SCC et est retourné par `largest_dependency_scc_size` sous le champ `sigma_upper_bound`. Il donne à l'approximation primal-dual un facteur numérique certifié à partir de la seule instance, sans énumération des obstructions. Le champ `max_obstruction_seen` reste seulement une borne inférieure sur la vraie \(\sigma\).

## H6. Réduction Set Cover et barrière paramétrée

Soit un Set Cover \((U,(A_j),k)\).

**Version pondérée compacte :** variables \(u\in U\), sélecteurs \(s_j\), règles \(\{s_j\}\to u\) si \(u\in A_j\), et \(U\to s_j\). Coûts 1 pour les sélecteurs et \(m+1\) pour les éléments. Une graine de coût \(\le k\le m\) équivaut à un set cover de taille \(\le k\).

**Version non pondérée à clones :** remplacer chaque élément par \(k+1\) clones ; chaque sélecteur couvrant un élément dérive tous ses clones ; une règle de prémisse « tous les clones » dérive chaque sélecteur. Sous budget \(k\), un élément non couvert exigerait d'initialiser ses \(k+1\) clones, impossible. Cette construction est un fpt-réduction de Set Cover vers la décision de graine de taille \(k\).

Les obstructions minimales de la réduction à clones sont exactement les étoiles \(S_{u,a}=\{u^a\}\cup\{s_j:u\in A_j\}\). Donc

\[
\sigma=1+\text{fréquence maximale d'un élément}.
\]

Sous la classification standard Set Cover \(W[2]\)-complet, la recherche de graine n'est donc pas FPT en \(k\) seul sauf si \(\mathrm{FPT}=\mathrm{W[2]}\). Cela cadre le paramètre \(\sigma\) comme une information structurelle réellement nécessaire à notre garantie FPT.

## H7. Validation locale

- 27 tests unitaires réussis (closure, hyper-reachability, co-atome, branch-and-bound, robustesse, primal-dual, réduction Set Cover et factorisation des noyaux terminaux).
- 8 000 systèmes Horn normalisés à 3 variables et 64 000 requêtes graine/oracle exhaustivement vérifiés.
- 100 réductions Set Cover pondérées comparées à l'énumération directe.
- 50 réductions Set Cover non pondérées par clones vérifiées par recherche de toutes les graines jusqu'au budget.
- 100 systèmes Horn aléatoires : certificats primal-dual vérifiés, optimum comparé à la force brute, borne \(\sigma\) validée.
- Ratio primal-dual maximal observé sur ces 100 instances : 2,0 ; ce résultat expérimental n'est pas une garantie générale.
- Cycle dirigé de 1 000 variables : graine de cardinalité 2 pour une perte, obtenue en un nœud de recherche.
- 200 systèmes Horn aléatoires de 1 à 8 variables : familles de graines minimales factorisées identiques à l’énumération globale, et optima pondérés identiques.
- 1 000 noyaux indépendants de taille 2 : 2 000 variables, 4 000 sous-ensembles locaux, `2**1000` graines minimales représentées implicitement en environ 0,133 s.

Résultats détaillés dans `closure_nuclei_research/results/set_cover_primal_dual_experiments.json` et `closure_nuclei_research/results/terminal_nucleus_factorization.json`.

## H8. Statut et pistes encore ouvertes

**Démontré dans le modèle fini défini :** oracle polynomial de co-atome ; branch-and-bound exact ; FPT en \((k,\sigma)\) ; critère de robustesse ; primal-dual et certificat ; borne SCC sur \(\sigma\) ; réductions depuis Set Cover.

**Classique / non revendiqué comme invention :** transversal pondéré, principe primal-dual borné par la taille des hyperarêtes, classification W[2] de Set Cover, SCC, Horn closure.

**Piste candidate :** réduire `κ` directement depuis les règles sans énumérer les graines locales ; produire une représentation symbolique des familles locales ; améliorer les ordres d’oracle sans perdre les garanties.

**Conduite :** ne pas effectuer de recherche en ligne sans demande nouvelle ; consigner toute piste et distinguer systématiquement démontré, expérimental, conjectural et réfuté.


# I. Factorisation exacte par noyaux terminaux — 7 décembre 2026

**Méthode : aucun accès au web.** Cette étape approfondit la décomposition récursive déjà présente dans `decompose_into_terminal_nuclei`.

## I1. Résultat démontré : les obstructions minimales se partitionnent par noyaux terminaux

Pour un univers courant `U`, projeter les règles dont la conclusion est dans `U` en remplaçant chaque prémisse `P` par `P∩U`. Enlever les faits `F_U=cl_U(∅)`. Sur `K_U=U\F_U`, construire le digraphe de dépendance avec un arc `p→q` lorsque `p` appartient à une prémisse non tautologique d'une règle de conclusion `q`. L'hyper-reachabilité interne d'une obstruction minimale montre qu'elle est fortement connexe dans ce digraphe. Elle est donc contenue dans une seule SCC. Répéter récursivement dans chaque SCC jusqu'à obtenir les noyaux terminaux.

**Théorème I.1.** Chaque stopping set minimal du système original appartient à un et un seul noyau terminal. Les stopping sets locaux d'un noyau terminal sont exactement les obstructions globales supportées dans ce noyau, car la projection conserve `P∩S` pour tout `S` contenu dans le noyau.

## I2. Conséquence démontrée : produit de toutes les graines minimales

Si `G_i` est la famille des graines génératrices inclusion-minimales du système projeté sur le noyau `C_i`, alors

`G = {B_1 ∪ ... ∪ B_t : B_i ∈ G_i}`.

La preuve utilise l'équivalence graine génératrice ↔ transversal de toutes les obstructions minimales et la partition des obstructions. Une graine globale est génératrice si et seulement si chaque restriction locale génère son noyau. La minimalité globale équivaut à la minimalité dans chaque noyau.

Cela donne exactement : coût minimum pondéré additif ; nombre de graines minimales multiplicatif ; nombre de graines optimales multiplicatif ; marginales d'inclusion calculées localement ; polynôme de coût global égal au produit des polynômes locaux. Aucune énumération des stopping sets n'est requise.

## I3. Algorithme exact FPT par taille maximale de noyau

Poser `κ=max_i |C_i|`. Énumérer tous les `2^{|C_i|}` sous-ensembles de chaque noyau, retenir ceux qui génèrent localement, et vérifier la minimalité en supprimant chaque variable individuellement. Cette dernière condition suffit pour une fermeture monotone : tout sous-ensemble propre est contenu dans un sous-ensemble obtenu par suppression d'un élément.

Complexité conservatrice : `O(κ 2^κ poly(n,m,L))`. Donc le problème pondéré, le comptage des graines minimales, le nombre d'optimums, les marginales et le polynôme de coût sont FPT en `κ`. La taille `κ` se calcule depuis les règles sans énumérer les obstructions. Il peut néanmoins valoir `n`, donc ce résultat n'implique pas une résolution polynomiale générale.

## I4. Validation différentielle

- 27 tests unitaires réussis.
- 200 systèmes Horn aléatoires de 1 à 8 variables : comparaison de la famille complète des graines minimales factorisées avec une énumération globale des `2^n` graines ; 200/200 familles identiques.
- Les 200 optima pondérés locaux égalent les optima globaux par force brute.
- Une famille de 1 000 noyaux indépendants de taille 2 (2 000 variables, 2 000 règles) examine 4 000 sous-ensembles locaux, représente exactement `2**1000` graines minimales (302 chiffres), et calcule le coût optimal 1 000 et le nombre d'optimums `2**1000` en environ 0,126 s sur l'environnement de test.

## I5. Fichiers et statut

- `closure_nuclei_research/src/horn_nucleus_factorization.py` : facteur exact par noyaux terminaux.
- `closure_nuclei_research/NOTE_TERMINAL_NUCLEI_FPT.md` : définitions, preuves et complexité.
- `closure_nuclei_research/experiments/experiment_terminal_nucleus_factorization.py` et `results/terminal_nucleus_factorization.json` : validation reproductible.

**Démontré dans le modèle fini défini :** partition des obstructions ; produit cartésien de toutes les graines minimales ; optimisation et statistiques exactes ; FPT en la taille maximale d'un noyau terminal.

**Expérimental :** différentiel sur 200 systèmes et exemple de 1 000 noyaux.

**À établir :** originalité bibliographique ; familles naturelles où `κ` est petit alors que d'autres paramètres usuels sont grands ; décomposition plus fine sans énumérer les graines locales ; représentation symbolique type ZDD/BDD des familles locales.

**Conduite :** aucune recherche en ligne ; consigner les preuves, contre-exemples, expériences et pistes ouvertes dans le présent carnet maître.


# K. Fiabilité probabiliste maximale sous budget — 7 décembre 2026

**Méthode : aucune recherche en ligne.** Cette section termine l'optimisation probabiliste annoncée dans l'étape précédente et consigne les résultats reproductibles.

## K1. Modèle

- Système fini de règles définies de Horn `P -> q`.
- Décomposition déterministe en noyaux terminaux disjoints `K_i`.
- Une variable sélectionnée `v` coûte un entier positif `c_v` et échoue indépendamment avec probabilité rationnelle `q_v`.
- Après les défaillances, les variables survivantes doivent encore générer l'univers.
- Budget total entier `C`.

L'objectif est de maximiser la probabilité de reconstruction parmi toutes les sélections de coût au plus `C`.

## K2. Théorème de fiabilité locale et globale

Pour un choix local `A ⊆ K_i`, définir

`R_i(A) = Σ_{T⊆A, cl_i(T)=K_i} Π_{v∈T}(1-q_v) Π_{v∈A\T}q_v`.

Comme toute obstruction minimale est contenue dans un unique noyau terminal, la reconstruction globale équivaut à la reconstruction de chaque noyau. Comme les noyaux sont disjoints et que les défaillances par variable sont indépendantes, les succès locaux sont indépendants. Par conséquent, pour `B_i=B∩K_i` :

`R(B) = Π_i R_i(B_i)`.

Cette identité ne vaut pas sous corrélations arbitraires entre les défaillances de noyaux différents.

## K3. Programmation dynamique exacte

Après énumération des options locales `A⊆K_i`, calculer coût `c_i(A)` et fiabilité `R_i(A)`. À coût local donné, conserver la meilleure fiabilité. Définir `D_i(c)` comme meilleure fiabilité produit sur les `i` premiers noyaux avec coût exactement `c` :

`D_0(0)=1`,

`D_i(c)=max_{A⊆K_i, c_i(A)≤c} D_{i-1}(c-c_i(A)) R_i(A)`.

La réponse est `max_{c≤C} D_t(c)`. La récurrence est exacte car les probabilités locales sont non négatives et les futurs facteurs ne dépendent pas des choix des noyaux précédents.

## K4. Complexité

Soit `κ=max_i |K_i|`. Pour un noyau de taille `k`, il existe `2^k` sélections locales, et une sélection `A` possède `2^{|A|}` scénarios de survie. Le nombre de couples `(A,T)` avec `T⊆A` est `Σ_A 2^{|A|}=3^k`. La préparation des fiabilités locales coûte donc au plus `O(Σ_i 3^{|K_i|} L_i)` évaluations de taille polynomiale, où `L_i` est la taille de l'encodage du noyau. La DP utilise au plus `O(C Σ_i 2^{|K_i|})` transitions. Le procédé est exact, FPT en `κ`, pseudo-polynomial en le budget entier `C`, en nombre d'opérations arithmétiques. La taille binaire des fractions exactes constitue un coût supplémentaire.

## K5. Validation

- 29 tests unitaires réussis dans la suite complète (2.524 s au dernier passage).
- 84 instances aléatoires (1–7 variables) comparées précédemment à l'optimisation globale exhaustive.
- 200 nouvelles instances aléatoires (1–8 variables) : fiabilité optimale et coût optimal identiques à la force brute globale.
- Grande famille : 1 000 noyaux indépendants de deux variables, 2 000 variables, 2 000 règles, budget 1 500, probabilité de panne 1/10 par variable sélectionnée.
- Le résultat prend 500 paires avec une variable et 500 paires avec deux variables.
- Fiabilité exacte : `(9/10)^500 (99/100)^500`, soit environ `8.686643900269858e-26`.
- 4 000 options locales, 9 000 scénarios locaux de panne et 3 750 000 transitions DP.
- Temps mesuré du dernier passage : environ 16.47 s, dépendant de l'environnement.

## K6. Limites et pistes consignées

1. Défaillances corrélées : remplacer le simple produit par une décomposition du graphe probabiliste de dépendance ; envisager une DP sur treewidth.
2. Noyaux terminaux volumineux : remplacer l'énumération `3^κ` par une DP locale sur décomposition ou une représentation symbolique BDD/ZDD.
3. Plusieurs budgets : DP multidimensionnelle, pseudo-polynomiale dans le produit des budgets.
4. Probabilités conditionnelles : modèle probabiliste graphique plutôt que variables indépendantes.
5. Sortie certifiable : conserver tables locales rationnelles, pointeurs DP et vérificateur indépendant de la sélection optimale.
6. Améliorer le temps du benchmark homogène en agrégeant les noyaux isomorphes et les profils de coûts/probabilités identiques ; ceci est une optimisation supplémentaire, distincte du solveur général.

**Statut :** factorisation de la fiabilité et récurrence DP démontrées dans le modèle indépendant ; différentiel 200/200 validé ; benchmark à 1 000 noyaux validé. Pas de revendication de tractabilité polynomialement générale.


---

# L. Démineur — banc d'essai exécutable de la règle du Wumpus — 9 décembre 2026

**Méthode : aucun accès au web**, conformément à la consigne G.

Le module `Maths/demineur/` implémente un démineur paramétrique (4×4 à 40×40)
dont le solveur applique la règle de `Dev_wumpus.py` à la lettre, puis deux
barreaux au-dessus. Il sert de terrain d'essai à la formalisation Horn : le
démineur fournit des instances naturelles, visuelles, et un oracle de référence
par énumération exhaustive.

## L1. Transposition

- Lemme 1 du Wumpus (`beta = k/d`) : reproduit par `solver.compteurs()`, affiché
  dans l'interface (option « afficher β »).
- Lemme 2 (`beta = 0` ⟺ voisin traité sans brise) : devient « chiffre dont le
  quota de mines est déjà expliqué ailleurs ⟹ voisines restantes sûres ».
- Interdiction d'entrer sans preuve : le solveur n'ouvre que des cases prouvées.
- `cautious_probe` (l'oracle qui donne la réponse) : devient la devinette
  comptée à part. Ce qui n'est pas prouvé est payé en coups risqués, jamais en calcul.

## L2. Énoncé central, et sa restriction honnête

**Testé / démontré par cas dégénéré :** la règle locale du Wumpus correspond au
fragment Horn du démineur, c'est-à-dire aux contraintes de cardinalité
`sum_{N(c)} x = k_c` lorsque `k_c = 0` (toutes sûres) ou `k_c = |cells|`
(toutes mines). Dans ces deux cas la conclusion est une clause unitaire et la
fermeture monotone s'applique telle quelle.

**À établir (obstacle structurel, pas un détail) :** dès que
`0 < k_c < |cells|`, la contrainte n'est pas une clause de Horn : « au moins une
parmi trois » possède trois littéraux positifs, et « au plus une » est une
conjonction de clauses négatives binaires. L'appareil de la section B6
(fermeture, stopping sets, graines, factorisation par noyaux) ne s'applique donc
**pas** tel quel au démineur entier. La généralisation visée est
**Horn → contraintes pseudo-booléennes / CSP**, avec redéfinition de :
fermeture := propagation unitaire sur cardinalités ; ensemble d'arrêt := résidu
de frontière où toute contrainte garde de la marge ; graine := cases à sonder.
C'est la ligne B3 du présent carnet, rendue testable.

## L3. Ce qui survit à la généralisation, et qui est vérifié ici

- **Partition en noyaux = composantes connexes de la frontière.** Le niveau
  exact du solveur énumère par composante puis combine par programmation
  dynamique à comptage sur le total de mines, ce qui suppose et utilise
  l'indépendance des facteurs (théorème I.1, I.2 dans leur forme Horn).
  **Différentiel : 87 à 229 probabilités marginales comparées à l'énumération
  intégrale, 0 désaccord** (`tests_solver.cjs`, test 7).
- **`kappa` comme paramètre de coût.** Mesuré en jeu réel : `kappa` moyen de 2,0
  (9×9/10) à 7,0 (20×20/60), pointes à 26–27 ; part d'états où le noyau dépasse
  le plafond d'énumération jusqu'à 6,8 %. Quand le plafond est atteint, le
  solveur se retire volontairement sur le niveau inférieur **sans rien affirmer
  de plus** (comportement testé, pas seulement annoncé).

## L4. Statistiques (banc apparié : mêmes plateaux pour les trois niveaux)

Victoires en mode strict (aucune devinette), 6 configurations :

| plateau | L0 (règle du Wumpus) | L1 (+ résolution) | L2 (+ comptage exact) |
|---|---|---|---|
| 9×9/10 | 31/40 | 35/40 | 38/40 |
| 12×12/22 | 9/30 | 19/30 | 24/30 |
| 16×16/40 | 6/25 | 11/25 | 16/25 |
| 20×20/60 | 5/15 | 11/15 | 12/15 |
| 9×9/20 (dense) | 0/30 | 1/30 | 2/30 |

**Démontré par l'expérience (sur les familles testées) :** 0 mort en mode strict,
18 lignes consécutives — la sonorité se transpose. **Gains exclusifs appariés
toujours dans le sens montant** (jamais une partie gagnée par le niveau faible
et perdue par le fort), sur les six configurations.

**Mesuré :** l'utilité par état de L1 sur L0 est grande (198 à 1 184 états sur
194 à 1 469), celle de L2 sur L1 plus rare mais décisive (62 à 444 états) : la
résolution travaille presque partout, le comptage débloque les positions
désespérées.

## L5. Méthode reproductible, et les défauts qu'elle a attrapés

Oracle indépendant par énumération exhaustive (tous placements cohérents avec
les chiffres et le total de mines), contrôle de fermeture, contrôle de négation
(8 870 cas indécidables : 0 conclusion indue), appariement par graine injectée.
Quatre défauts réels n'ont survécu à aucun de ces contrôles :

1. harnais d'expérience cliquant une case aléatoire autre que la case garantie
   sans mine → 87 fausses morts en mode strict ;
2. test d'inclusion de la règle de résolution écrit à l'envers (`B ⊆ A` au lieu
   de `A ⊆ B`, avec filtre `|B| > |A|` en amont) → barreau L1 intégralement mort,
   repéré par « 0 gain sur 6 000+ états », cloué par contre-exemple minimal ;
3. régression de performance dès le barreau réparé (pool de contraintes
   réinjectées non borné) : 1 s → 400 s, puis 1 s après bornage utile ;
4. double soustraction dans le poids de la DP de comptage → marginales fausses.

**Conduite :** la leçon méthodologique rejoint la règle G. Chaque énoncé nouveau
doit venir avec un oracle indépendant et un contrôle de négation ; un barreau
d'algorithme qui ne gagne jamais rien est un défaut à prouver, pas un résultat à
publier.

## L6. Fichiers

`Maths/demineur/` : `index.html`, `solver.js`, `tests_solver.cjs` (7 088
assertions, 1 s), `test_sous_ensemble.cjs`, `verif_page.cjs`,
`experiment_echelle.cjs`, `results/echelle_demineur.json`, `README.md`,
`NOTE_demineur.md`.

**Non vérifié :** rendu visuel de l'interface (aucun navigateur utilisé) ;
originalité bibliographique de L2 (consigne sans web).


---

# M. Noyau polynomial unique pour trois jeux — 9 décembre 2026

**Correction apportée à la section L.** Dans `Maths/demineur/`, le niveau « exact »
(L2) énumérait les noyaux : coût `O(2^κ)`. Il n'était **pas polynomial**. Il est
sorti du solveur et ne subsiste que comme oracle de référence dans les tests.
Le module `Maths/jeux/` fournit à la place un solveur intégralement polynomial
partagé par trois jeux (Wumpus, Démineur, Sudoku).

## M1. Un seul langage de contraintes

Variables à domaine fini ; deux familles de contraintes :

- `CARD(scope, lo, hi)` : `lo ≤ Σ x ≤ hi`, propagée par consistance des bornes,
  `O(|scope|)` par variable.
- `ALLDIFF(scope)` : propagée par **appariement biparti** (Kuhn) + composantes
  fortement connexes (Tarjan) + parcours à rebours depuis les valeurs libres,
  `O(n·E + n + V)`. **C'est la consistance générale de valeur exacte** sur
  all-different : aucun modèle perdu, vérifié par énumération brute.

Trois traductions, aucun solveur propre :

| | variables | contraintes | coup imposé |
|---|---|---|---|
| Wumpus | `F_x, W_x ∈ {0,1}`, plus `S_x` dérivée | `Σ_{N(c)} F = 0` si pas de brise ; `Σ W = 1` ; `Σ F = k` | `dom(S_x) = [1]` |
| Démineur | `M_x ∈ {0,1}` | `Σ_{N(c)} M = n_c` ; `Σ M = total` | `dom(M_x) = [valeur]` |
| Sudoku | 81 variables `1..9` | 27 `ALLDIFF` | `dom(c) = [valeur]` |

Point d'unification décisif : la sûreté d'une case du Wumpus n'est pas un test
écrit dans le jeu, c'est une variable contrainte (`F+S ≤ 1`, `W+S ≤ 1`,
`F+W+S ≥ 1`) que le même propagateur de bornes réduit. Un seul endroit du code
décide « imposé / bloqué / moindre risque » ; le contrôle automatique échoue si
un jeu contient cette décision.

## M2. Où la polynomialité est payée : la saturation par inclusion

La règle `vivants(A) ⊆ vivants(B) ⇒ CARD(B∖A, [lo_B − hi_A, hi_B − lo_A])` est
sonore (20 000 systèmes `CARD` avec contrainte globale, contre énumération
exhaustive : zéro contre-exemple). Mais sa fermeture **à fond** peut engendrer
un nombre exponentiel de contraintes. On la borne donc :

```
budget = Σ|scope| + 2 · (nombre de contraintes)     (8 dérivations max par passe)
```

Contrôlé à l'exécution : `dérivées ≤ budget` (20×20 : 35 pour 693). **C'est le
seul endroit du noyau où la complétude est échangée contre la polynomialité.**
Une file de travail (seules les variables dont le domaine vient de changer sont
réexaminées) divise le temps par 2 à 6 sans perdre une seule preuve sur les
instances testées (10 625 preuves avant et après).

## M3. Ce qu'aucun propagateur polynomial ne pourra jamais décider

- Démineur : « cette case **peut-elle** porter une mine » = consistance d'un
  système de cardinalités sur la grille, NP-complet ; la matrice d'incidence
  n'est pas totalement unimodulaire, donc la relaxation linéaire non plus ne
  suffit pas.
- Sudoku : vérifier l'**unicité** d'un puzzle = compter les solutions.
  Contournement utilisable : on ne creuse un trou que si le noyau termine la
  grille en ne jouant que des coups imposés ; une chaîne de coups imposés
  produit une solution unique par induction. Mesure : 20 grilles sur 20 finies
  sans devinette, toutes valides, **toutes identiques à la grille de départ**.

Donc : le noyau est **juste et nécessairement incomplet**. Le mode strict de
l'interface matérialise cet énoncé (il s'arrête, compte `κ`, et le dit).

## M4. Coût mesuré de la polynomialité

Comparaison appariée, 25 parties 9×9/12, mêmes graines : noyau polynomial
10 625 preuves de case sûre, ancien exact (énumération à plafond κ≤18) 10 025 ;
**0 perdue, 600 gagnées**. Sur cette famille, la polynomialité ne coûte donc
rien — l'ancien niveau butait sur son plafond. En temps réel c'est l'inverse :
61 µs/état pour le polynomial contre 23 µs/état pour l'exact. **Polynomial ne
veut pas dire rapide aux tailles pratiquées** ; la constante de la saturation
pèse plus lourd que l'énumération de petits noyaux.

## M5. Défauts attrapés par les oracles (méthode, pas résultat)

1. Kuhn relancé sur des variables déjà appariées → appariement corrompu (536
   désaccords sur 1 705 domaines).
2. Critère de support de valeur incomplet : il manquait « valeur d'où part un
   chemin alterné vers une **valeur libre** ». Contre-exemple minimal :
   `x0 ∈ {1,2,3}`, `x1 ∈ {2}` — la valeur 3 est supportée, ni l'appariement ni
   la SCC ne le voyaient (1 940 valeurs vraies effacées avant correction).
3. Générateur de sudoku invalide : permutation libre des 9 colonnes ; seules
   les permutations dans une pile de bandeaux préservent les blocs 3×3. Le
   propagateur disait vrai, c'est l'instance qui mentait.
4. Encodage du Wumpus auto-contradictoire : `S = 0` forcé sur une case visitée
   alors que `F + W + S ≥ 1` y impose `S = 1`.
5. Somme globale du démineur décalée de exactement |drapeaux| : drapeaux laissés
   dans la portée de la contrainte mais retirés du total.
6. Référence aliasée (la solution complète désignait la grille en cours de
   trouage) → critère de victoire faux 20 fois sur 20 alors que le moteur
   réussissait 20 fois sur 20.
7. Faute d'instrumentation : émettre une assertion par cellule et par état
   produisait 200 lignes répétées et masquait le signal. Le test réécrit compte
   et résume. Une fois corrigé, il a révélé 1 197 débordements réels de texte
   dans la cellule (le modèle produisait « sûre prouvée » que la vue devait
   peindre dans 20 pixels).

## M6. Fichiers

`Maths/jeux/` : `moteur.js` (le noyau), `jeux.js` (les traductions), `index.html`
(interface unique à sélecteur de jeu), `tests_moteur.cjs` (15), `tests_jeux.cjs`
(9), `tests_rendu.cjs` (51 377 cases du chemin d'affichage, 0 anomalie),
`verif_page.cjs` (41), `debug_{alldiff,sudoku,groupe,inclusion}.cjs`,
`bench_complexite.cjs` → `results/complexite.json`, `README.md`,
`NOTE_unification.md`.

**Non vérifié :** rendu visuel (aucun navigateur utilisé) ; originalité
bibliographique (consigne sans accès au web, cf. règle G).

