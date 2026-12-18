# Jusqu’où va la propagation sans énumération ?

Le laboratoire utilise un noyau commun aux quatre jeux. Le compteur exact reste dans les tests Node. Pour observer une tentative depuis une grille vide, choisir la reine 11, 12 ou 13 dans les cas de recherche, charger la position puis lancer **Déduire en continu**. Le 10 × 10 à dix couleurs reste un exemple de réfutation par les contraintes.

## Des faits aux essais

Sur un plateau vide, permuter deux couleurs conserve les contraintes. Si une solution existe et utilise plusieurs couleurs, aucune case ne peut être forcée à porter une étiquette précise. Il faut distinguer deux résultats.

1. **Faits certains.** Après les filtres détaillés ci-dessous, le noyau propage séparément les deux valeurs d’une variable binaire. Toute conséquence commune est nécessaire. Si une polarité est réfutée, les conséquences de l’autre sont nécessaires. Ce filtre examine au plus 128 pivots par passe, sur quatre passes, sans récursion.
2. **Choix provisoires.** On soustrait les faits fixés de chaque intervalle de cardinalité [lⱼ, hⱼ]. Les autres variables commencent à zéro dans un tampon séparé. Pour la somme sⱼ de chaque ligne, le déficit est D = Σⱼ max(0, lⱼ − sⱼ). Un ajout dans une demande insatisfaite évince une valeur active dans chaque ligne saturée qui n’a pas déjà été libérée. Les sommes restent donc sous leurs plafonds. Une valeur fixée ne peut être évincée. Le score calcule la variation exacte de D sur les lignes touchées, avec un coût de retrait, une pénalité temporaire de réinsertion et une perturbation pseudo-aléatoire. Une remontée de D reste possible pour sortir d’un minimum local.

Le noyau retient le plus petit D rencontré dans la tentative. Si D = 0, toutes les lignes sont satisfaites et le noyau les vérifie à nouveau. Sinon le meilleur état peut être impossible à compléter. Le Démineur et le Wumpus demandent une certitude pour jouer, même si un monde possible est trouvé.

Pour une taille explicite S du système résiduel, une propagation conditionnelle coûte au plus O(S²) car chaque variable ne déclenche ses incidences qu’une fois et chaque relecture coûte O(S). Un pas de réparation coûte au plus O(S²) pour O(S) candidats et O(S) incidences par candidat, retraits compris. Le budget B plafonné à 150 000 donne O(B S²) pour cette marche. La mémoire supplémentaire est linéaire en S. Il n’y a ni arbre de recherche ni énumération des solutions. La limite porte sur une exécution, une relance manuelle change la graine.

### Une déduction supplémentaire reproductible

Soient 101 bits x₀ à x₁₀₀. Imposons x₀ + xᵢ ≤ 1 pour i de 1 à 50 et au moins 51 bits vrais parmi x₁ à x₁₀₀. Cette dernière portée dépasse le plafond du filtre de supports. Le banc vérifie que la fermeture précédente laisse x₀ inconnu. Avec x₀ = 1, il ne reste que 50 places pour 51 unités. Le nouveau filtre conclut donc x₀ = 0. La contrainte reste réalisable en prenant tous les autres bits à 1.

### Mesures sur grille vide

Première tentative, graine 1, N couleurs. Les nombres indiquent des cases simultanément remplies sans conflit. Les deux budgets suivent la même trajectoire.

| N | 30 000 corrections maximum | 150 000 corrections maximum |
|---|---:|---:|
| 5 | 25/25 | 25/25 |
| 7 | 49/49 | 49/49 |
| 11 | 114/121 | 115/121 |
| 12 | 135/144 | 136/144 |
| 13 | 161/169 | 161/169 |

Le plateau 13 illustre la limite de la marche. Quintupler le budget n’améliore pas son meilleur score sur cette graine. Les témoins par réflexions du rapport 12 × 12 sont archivés séparément. Le noyau ne les charge jamais.

## Méthode

Un fait est une variable binaire fixée après le point fixe de base (bornes, inclusion, appariements). Un placement peut provoquer de nombreuses exclusions. Les deux mesures ne sont donc pas interchangeables. Une réfutation est comptée séparément. Le mode polynomial travaille sur des relations locales d’arité bornée, sans parcours d’un arbre de solutions. Le test oracle remplace countModels par une fonction qui déclenche une erreur pendant cette phase.

## Règles et justification

1. **Recouvrement saturé.** La différence des sommes sur A et B est au plus |A ∖ B|. Si la borne basse de A moins la borne haute de B atteint cette quantité, chaque variable de A ∖ B vaut 1 et chaque variable de B ∖ A vaut 0. Une valeur supérieure est impossible. L’oracle a isolé le cas des sommes 3 sur {0,1,2,3,4,5} et 2 sur {0,2,3,4,5,6,7}. La soustraction donne x₁ − x₆ − x₇ = 1 et tranche trois bits immédiatement.
2. **Couverture par cliques.** Si une demande de k littéraux vrais se partitionne en k groupes de littéraux mutuellement incompatibles, chaque groupe contribue exactement une unité. Une partition en moins de k groupes réfute la demande. Une partition gloutonne suffit pour une preuve, son échec ne permet aucune conclusion.
3. **Supports communs.** Pour une demande de k témoins dans C, toute paire x,y qui laisse moins de k éléments compatibles dans C est interdite. De plus, si x exclut z et y exclut la négation de z, x et y ne peuvent coexister. Quand x = y, cela élimine x. Les arêtes ainsi calculées sont réutilisables, par induction sur l’ordre d’ajout.
4. **Projection.** Pour un symbole ou une couleur, on ne conserve que les demandes entièrement incluses dans le groupe. Cela relâche le problème. Pour une paire x,y, on réunit ses interdictions dans B. Dans une demande C, tout candidat en conflit avec chaque élément de C ∖ B doit rejoindre B. Si B finit par exclure x ou y, la paire est impossible. Sur le placement d’une couleur en 6 × 6, cette étape a permis de retrouver les 12 exclusions manquées par les supports simples.
5. **Supports ternaires.** Pour un pivot p, le masque M[y] rassemble les z interdits conjointement avec p et y. Pour une demande C de seuil 1, ajouter à M[y] l’intersection des M[t] pour t dans C ∖ M[y] est sûr. Toute solution contenant p et y doit en effet contenir au moins un tel t. Si ce calcul élimine tous les témoins d’une demande sous p, on exclut p. La sélection des pivots et les plafonds peuvent laisser des preuves inachevées.
6. **Renommage.** Pour les traducteurs invariants par permutation des symboles, une unité complète contenant tous les symboles déjà employés permet de fixer un ordre des autres symboles. Toute solution se renomme pour respecter cet ordre. Une contradiction se transporte donc à l’original. Pour une valeur libre, une conclusion ne se transporte que si elle est commune à toute son orbite. Une coloration arbitraire de la première ligne ne devient jamais un coup forcé.

7. **Produit de trois demandes.** Le détail et le test de retrait de la règle figurent ci-dessous.
8. **Relâchement des indices.** Les solutions d’une position partielle forment un sous-ensemble des solutions du système débarrassé de ses indices. Si le noyau réfute le relâchement, la contradiction se transporte. Ce test n’est lancé que sur certaines structures pour économiser du temps. Le cache contient le résultat structurel avec une clé qui décrit les contraintes et les applications des groupes.

Les relations binaires sur les littéraux initiaux ont au plus O(V²) entrées pour V variables binaires. Une tranche ternaire conserve O(V²) bits par pivot traité successivement. Les balayages portent sur des littéraux, des paires et des contraintes, avec un nombre borné de passes. Aucun sous-ensemble arbitraire n’est généré dans ce mode. Les plafonds de travail, la taille des projections, la réduction de parité et les limites de réinjection rendent la propagation incomplète. Le compteur, potentiellement exponentiel, a ses propres plafonds.

## Graphe de la reine

N couleurs pour un échiquier N × N. Avec la première ligne ordonnée, les nombres de solutions sont divisés par N! par rapport aux colorations étiquetées. L’oracle indépendant de test construit les placements d’une couleur puis compte les couvertures disjointes par programmation dynamique sur les masques de cases occupées. Il calcule aussi les fréquences par un passage inverse. Les tailles 4 à 6 sont recoupées avec le compteur générique.

| N | Solutions à première ligne ordonnée | Ancien mode sur cette position | Nouveau mode sur cette position | Plateau vide, nouveau mode |
|---|---:|---|---|---|
| 4 | 0 | Réfutation | Réfutation | Réfutation |
| 5 | 2 | 20 faits | 20 sur 20 | Aucune couleur imposée |
| 6 | 0 | Réfutation | Réfutation | Réfutation |
| 7 | 4 | 0 fait | 42 sur 42 | Aucune couleur imposée |
| 8 | 0 | Indécis | Réfutation | Réfutation |
| 9 | 0 | Indécis | Réfutation | Réfutation |
| 10 | 0 | Indécis | Réfutation structurelle | Réfutation |

### Comment le 10 × 10 est réfuté

L’oracle hors ligne trouve 724 façons de placer dix reines d’une seule couleur sans attaque. Il ne trouve aucune couverture disjointe de l’échiquier avec dix couleurs. L’obstruction est collective. Le calcul en page ne reçoit ni les placements ni leur nombre.

Avec dix couleurs, toute ligne complète, toute colonne complète et chacune des deux grandes diagonales contient chaque couleur une fois. Le noyau choisit parmi les unités complètes celle qui maximise la somme des nombres d’unités complètes incidentes à ses cases. Sur le 10 × 10, la diagonale principale est choisie. Le renommage conserve l’existence d’une solution. Fixer la première ligne reste valable pour l’oracle mais donne une propagation différente.

Le noyau traite ensuite des demandes génériques « au moins un » et des incompatibilités.

1. Dans une projection, T[x,y] décrit les tiers encore compatibles avec x et y. Un triplet x,y,z présent dans une solution doit avoir, dans chaque demande D, un témoin dans D ∩ T[x,y] ∩ T[x,z] ∩ T[y,z]. Une intersection vide permet de supprimer le triplet dans ses trois orientations. Les indices répétés sont permis. Les suppressions n’enlèvent jamais un triplet vrai.
2. On prend trois demandes disjointes dans chaque projection traitée. Leur produit booléen représente la disjonction des conjonctions x ∧ y ∧ z. Il faut qu’au moins une de ces conjonctions reste possible. L’arité trois est fixe. On ne prolonge pas un produit en une affectation complète. Pour chaque support, on propage deux masques, les variables encore possibles et les variables nécessaires. Un témoin unique est nécessaire. Toute paire nécessaire restreint les possibles à son masque T.
3. Deux supports sont incompatibles si leurs variables nécessaires contiennent une paire interdite. Pour chaque demande couverte par les projections, la réunion des supports permettant au moins un de ses témoins est une nouvelle demande. La propagation ternaire de la règle 5 s’applique à ces relations. On projette ensuite sur les variables initiales les exclusions et les obligations communes.
4. Le 10 × 10 donne **450 supports locaux**, dont **35** dans la plus petite des demandes de produit. Les 35 sont incompatibles avec leur propre présence après propagation. Ce sont des tuples locaux, pas des colorations de l’échiquier. La trace est un diagnostic d’exécution, pas un certificat formel autonome.

Le test de retrait dans `oracle_poly.cjs` désactive les produits en gardant la nouvelle normalisation. La grille vide reste alors indécise. Les deux modifications ont donc un rôle observable. En présence d’indices, la réfutation structurelle suffit aussi sur le 10 × 10 à dix couleurs.

### Complexité et limites

Pour des blocs disjoints et V variables, la somme des cubes des tailles de blocs est au plus V³. Les produits ont donc au plus V³ supports, et la matrice de conflits des supports au plus V⁶ bits. Les intersections de masques ont un coût polynomial en leur longueur. Les passes locales et les passes de résolution sont bornées et les indices de boucle parcourent des relations d’arité fixe. Les masques de tiers sont stockés par paire, sans arbre de recherche. La normalisation ne rappelle jamais la normalisation sur une position déjà normalisée.

La page fixe notamment des plafonds à 81 variables par projection, 900 supports de produit et 4 500 000 visites de demandes dans le filtrage des produits. Atteindre une limite laisse les supports non traités possibles. L’absence de réfutation ne démontre pas l’existence d’une solution. Le 12 × 12 est désormais résolu par une construction symétrique. Le [rapport mathématique](rapport_reine_12.html) détaille les contraintes supplémentaires du quotient et la règle commune de cohérence de chemins.

### Borne de coloration

Le degré maximal vaut 4N − 4 pour N impair et 4N − 5 pour N pair. Les lignes et colonnes donnent 2N − 2 voisins. Les deux diagonales passant par la case ont au plus 2N − 2 autres cases au total pour N impair et 2N − 3 pour N pair, maximum atteint au centre.

Une borne supérieure plus serrée est donnée par le premier entier m ≥ N premier avec 6. La coloration (r + 2c) modulo m est valide car les écarts le long des directions d’attaque sont ±d, ±2d ou ±3d avec 0 < d < N. Le réglage de la palette utilise seulement la valeur de m, plafonnée à N². Le moteur ne reçoit aucune coloration prédéfinie. Pour N = 12, le témoin archivé donne une borne plus précise que le réglage général. Le 2 × 2 est traité comme une clique de quatre sommets. Pour le 3 × 3, centre et coins forment une clique de cinq sommets. Une ligne donne toujours la borne inférieure N.

En dimension dix, le noyau exclut dix couleurs et la construction en garantit onze. **χ(Q₁₀) = 11**. Le pilote distingue les coups forcés des choix issus d’une coloration vérifiée. Le renommage laisse les couleurs interchangeables.

Trente positions partielles supplémentaires aux ordres 5, 7 et 11 ont été contrôlées contre une coloration témoin tenue à l’écart du moteur. La compatibilité avec un témoin ne prouve pas qu’un fait est universel.

## Sudoku 16 × 16

Le banc masque une grille valide selon 21 tirages déterministes. L’ancien mode désactivait la parité au-delà de 1 200 variables et les essais au-delà de 2 400. Les 4 096 variables de cette traduction le ramenaient donc au niveau de base. Le nouveau mode compte les inconnues résiduelles pour la parité, avec une limite supplémentaire sur la taille initiale.

- 212 faits supplémentaires dont 36 placements au total.
- 15 comptages complets sous 25 000 nœuds, 84 faits retrouvés sur 84. Seules quatre de ces positions possèdent des faits supplémentaires.
- Six comptages interrompus. Le témoin confirme la compatibilité des conclusions, leur exhaustivité reste inconnue.
- Le cas rejouable à 96 solutions apporte 69 faits dont 24 placements.

Ces mesures portent sur des positions et une famille de grilles. Elles ne mesurent ni un taux de victoire général ni l’originalité bibliographique des règles.

## Reproduction

Depuis le dossier Maths avec Node.js, sans dépendance externe.

```sh
node oracle_poly.cjs
node test_laboratoire.cjs
node oracle_reine_12.cjs
```

Le second banc vérifie notamment 1 200 petits systèmes aléatoires par énumération exhaustive indépendante, 400 systèmes ciblant les produits, la borne de coloration pour les ordres 1 à 40, les commandes des exemples dans un DOM simulé et le pilote continu sur les quatre jeux. Le module `compteur_hors_ligne.cjs` est chargé uniquement par les bancs. Il ne valide pas le rendu visuel du navigateur.
