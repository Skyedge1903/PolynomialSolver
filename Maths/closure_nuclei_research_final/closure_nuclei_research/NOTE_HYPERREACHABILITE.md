# Minimalité des stopping sets par hyper-reachabilité interne

## 1. Modèle

Un système fini de règles définies est une famille
\[
\mathcal R=\{P_r\to q_r:r\in R\},\qquad P_r\subseteq V,\ q_r\in V.
\]
Un ensemble non vide \(S\subseteq V\) est stopping si chaque règle dont la conclusion appartient à \(S\) a au moins une prémisse dans \(S\) :
\[
q_r\in S\implies P_r\cap S\ne\varnothing.
\]

Pour un stopping set \(S\), projetons les règles sur \(S\) :
\[
\mathcal R_S=\{(P_r\cap S)\to q_r:q_r\in S\}.
\]
Toutes les prémisses projetées sont non vides. Notons \(\operatorname{cl}_S\) la fermeture de Horn induite par \(\mathcal R_S\).

## 2. Théorème

**Théorème.** Un stopping set non vide \(S\) est minimal par inclusion si et seulement si
\[
\forall x\in S,\qquad \operatorname{cl}_S(\{x\})=S.
\]

Équivalemment, pour tout \(\varnothing\ne X\subsetneq S\), il existe une règle \(P_r\to q_r\) telle que
\[
q_r\in S\setminus X,\qquad
\varnothing\ne P_r\cap S\subseteq X.
\]

### Preuve

Supposons d'abord \(S\) minimal stopping et fixons \(x\in S\). Soit
\[
R_x=\operatorname{cl}_S(\{x\}).
\]
Si \(R_x\ne S\), alors \(T=S\setminus R_x\) est non vide. Pour tout \(q\in T\) et toute règle \(P\to q\), le caractère stopping de \(S\) donne \(P\cap S\ne\varnothing\). Si \(P\cap T=\varnothing\), alors \(P\cap S\subseteq R_x\), donc la règle projetée aurait dérivé \(q\) dans \(R_x\), contradiction. Ainsi chaque règle concluant dans \(T\) a une prémisse qui rencontre \(T\) : \(T\) est stopping, contradictoire à la minimalité de \(S\).

Réciproquement, supposons que \(T\subsetneq S\) soit un stopping set non vide. Choisissons \(x\in S\setminus T\). La fermeture interne issue de \(\{x\}\) ne peut jamais entrer dans \(T\). En effet, si une règle concluait dans \(T\), son prémisse projetée devrait rencontrer \(T\), puisque \(T\) est stopping. Une telle règle ne peut donc pas avoir sa prémisse entièrement dans \(S\setminus T\). On aurait alors
\[
\operatorname{cl}_S(\{x\})\subseteq S\setminus T\ne S,
\]
contradiction.

L'équivalence avec la condition de sortie est la reformulation de la saturation de tout ensemble non vide propre sous l'opérateur qui ajoute \(q\) dès qu'une prémisse projetée est contenue dans l'ensemble atteint.

## 3. Certificat

Pour chaque racine \(x\in S\), fournir un ordre
\[
x=v_0,v_1,\ldots,v_{|S|-1}
\]
et, pour chaque \(j>0\), une règle \(P_j\to v_j\) vérifiant
\[
P_j\cap S\subseteq\{v_0,\ldots,v_{j-1}\}.
\]
Avec le fait que \(S\) est stopping, cela certifie que la fermeture interne de chaque singleton est tout \(S\), donc la minimalité.

Le certificat contient \(|S|\) ordres de longueur \(|S|-1\), donc au plus \(O(|S|^2)\) paires sommet/règle. Sa vérification est polynomiale.

## 4. Contre-exemple à une fausse simplification

Pour les règles
\[
0\to1,\quad1\to0,\quad2\to3,\quad3\to2,
\]
\(S=\{0,1,2,3\}\) est stopping et aucun retrait unitaire n'est stopping. Pourtant \(S\) n'est pas minimal, car \(\{0,1\}\) et \(\{2,3\}\) sont des stopping sets propres.
La fermeture interne depuis 0 reste dans \(\{0,1\}\), ce qui réfute immédiatement la minimalité.

## 5. Implémentation et vérification

- `src/horn_nuclei.py:minimal_stopping_certificate`
- `src/horn_nuclei.py:verify_minimal_stopping_certificate`
- `experiments/verify_minimality_hyperreachability.py`
- `experiments/verify_minimality_random.py`

Résultats : 8 000 systèmes normalisés à 3 variables et 56 000 sous-ensembles ; 1 250 systèmes aléatoires de 4 à 8 variables et 122 750 sous-ensembles. Concordance exacte avec la définition exhaustive dans les deux campagnes.

## 6. Statut

La proposition et sa preuve sont autonomes dans le modèle défini. L'originalité académique par rapport aux notions connues de forte connexité d'hypergraphes dirigés / points fixes doit rester non revendiquée tant que la bibliographie n'est pas réexaminée. Conformément à la demande de l'utilisateur, aucune recherche en ligne n'est effectuée dans cette phase.


## 7. Lecture en termes de treillis des fermés

La caractérisation précédente peut se condenser en une propriété du système
restreint à `S` :

\[
\operatorname{Fix}(\operatorname{cl}_S)=\{\varnothing,S\}.
\]

En effet, `S` stopping équivaut à `cl_S(empty)=empty`. Si chaque singleton
engendre `S`, alors toute partie non vide engendre `S` par monotonie de la
fermeture ; il n'y a donc aucun fermé intermédiaire. Réciproquement, si les
seuls fermés sont `empty` et `S`, la fermeture d'un singleton, qui est un
fermé non vide, vaut nécessairement `S`.

On peut donc lire un stopping set minimal comme un sous-univers sur lequel la
fermeture projetée est **simple au sens où son treillis des fermés a exactement
deux éléments**.

## 8. Problème de cooccurrence et certificat NP

Considérons le problème de décision : étant donnés un système de Horn et deux
variables `u,v`, existe-t-il un stopping set minimal contenant simultanément
`u` et `v` ?

Un certificat est :
1. un sous-ensemble `S` contenant `u,v` ;
2. la vérification que `S` est stopping ;
3. pour chaque racine `x in S`, un ordre d'activation interne attestant
   `cl_S({x})=S`.

La taille du certificat est polynomiale (au plus quadratique en `|S|` en
nombre de couples sommet/règle), et sa vérification est polynomiale. Le problème
est donc dans NP. Aucune preuve de NP-difficulté n'est revendiquée ici.

Cette formulation corrige une tentative antérieure qui n'utilisait que deux
règles témoins, une pour `u` et une pour `v`. Deux témoins ne suffisent pas à
exclure un stopping sous-ensemble qui ne contient qu'un seul des deux sommets.
