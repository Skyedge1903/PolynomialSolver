# Spectral Color

Ouvrir index.html pour la visualisation. Pour exécuter la coloration RLF dans un environnement Python 3.10+ avec NetworkX, lancer `python rlf.py < triangle.col`. Les sommets voisins doivent recevoir des couleurs différentes. RLF construit des ensembles indépendants successifs, sans garantie d'optimalité.

Les essais SAT, Tabu, les graphes de reines, images, résultats et scripts d'origine sont dans [l'archive SpectralColor](../archive/SpectralColor/). Le laboratoire V6 reste autonome à la racine.

## Méthodes complémentaires

Dans un environnement Python 3.11 ou 3.12, lancer `python -m pip install -r requirements.txt`.

- sat.py recherche une coloration à k couleurs avec Glucose.
- tabu.py regroupe la coloration gloutonne et la recherche tabou.
- queen_graph.py explore la couverture de l’échiquier à partir des solutions du problème des reines.

Les trois scripts sont conservés avec leurs points d’entrée de recherche. Examiner leurs paramètres avant de lancer les calculs parallèles. Le premier instantané complet correspond à [19caf43](https://github.com/Skyedge1903/PolynomialSolver/commit/19caf43) dans l’historique fusionné.

