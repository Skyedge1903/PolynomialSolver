# Polynomial Solver

[Laboratoire d’inférence V6](laboratoire_inference_v6.html)

Ouvrir le fichier HTML dans un navigateur. Les quatre jeux partagent le même noyau de déduction et fonctionnent sans serveur.

Démineur · Wumpus · Sudoku · Reines et coloration du graphe

## Maths et recherche

- [Rapport Wumpus](Maths/RAPPORT.md) et [analyses](Maths/analyse/)
- [Note sur le noyau polynomial](Maths/NOTE_NOYAU_POLYNOMIAL.md)
- [Carnet de recherche](Maths/closure_nuclei_research_final/CARNET_RECHERCHE_MASTER.md) et [reproduction des expériences](Maths/closure_nuclei_research_final/closure_nuclei_research/REPRODUIRE.md)

Le dossier Maths conserve les fichiers d’origine. La V6 à la racine reste le point d’entrée.

## Spectral Color

Coloration de graphes, heuristiques et recherches sur les reines. Le dépôt et ses recherches sont regroupés dans [spectral-color](spectral-color/README.md).

## Noyau de déduction

[Ce que deux indices suffisent à prouver](https://doc.518.fr/s/Sm4ERpmGI)

Le module autonome inference.cjs fournit la même classe que le fichier HTML. Lancer `node test.cjs` pour contrôler leur synchronisation, reproduire l'exemple du démineur et comparer les déductions aux affectations exhaustives de petits systèmes.

```js
const Core = require('./inference.cjs')
const problem = new Core(3, [
  {vars:[0,1], lo:1, hi:1},
  {vars:[0,1,2], lo:1, hi:1}
])
console.log(problem.solve([-1,-1,-1]).state) // [-1,-1,0]
```

La valeur −1 marque une inconnue. Le moteur peut laisser des variables indéterminées.

Le [mode Live dans 518.fr](http://127.0.0.1:5180/live/polynomial-solver) donne accès au laboratoire intégré.