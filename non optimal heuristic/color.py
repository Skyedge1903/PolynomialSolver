import networkx as nx
import numpy as np
from typing import Dict, Optional, Tuple, Callable

# Assuming the DeterministicLLLGraphColoring class from previous
# I'll include it here for completeness

Coloration = Dict[str, Optional[int]]  # Nodes are strings like 'a', 'b', etc.

class DeterministicLLLGraphColoring:
    def __init__(
        self,
        G: nx.Graph,
        k: int,
        oracle: Callable[[nx.Graph, Coloration, str], Dict[int, float]],
        seed: Optional[int] = None
    ):
        self.G = G
        self.k = k
        self.oracle = oracle
        self.rng = np.random.default_rng(seed)

    def _expected_bad_events(self, coloration: Coloration) -> float:
        expected = 0.0
        nodes = list(self.G.nodes())
        for u, v in self.G.edges():
            cu = coloration.get(u)
            cv = coloration.get(v)
            if cu is not None and cv is not None:
                if cu == cv:
                    expected += 1.0
                continue
            if cu is not None:
                probas_v = self.oracle(self.G, coloration, v)
                sum_v = sum(probas_v.values())
                expected += probas_v.get(cu, 0.0) / sum_v if sum_v > 0 else 1.0 / self.k
            elif cv is not None:
                probas_u = self.oracle(self.G, coloration, u)
                sum_u = sum(probas_u.values())
                expected += probas_u.get(cv, 0.0) / sum_u if sum_u > 0 else 1.0 / self.k
            else:
                probas_u = self.oracle(self.G, coloration, u)
                probas_v = self.oracle(self.G, coloration, v)
                sum_u = sum(probas_u.values())
                sum_v = sum(probas_v.values())
                if sum_u > 0 and sum_v > 0:
                    prob_same = sum(
                        (probas_u.get(c, 0.0) / sum_u) * (probas_v.get(c, 0.0) / sum_v)
                        for c in range(self.k)
                    )
                    expected += prob_same
                else:
                    expected += 1.0 / self.k
        return expected

    def color_deterministic(self) -> Tuple[bool, Coloration]:
        coloration: Coloration = {node: None for node in self.G.nodes()}
        remaining_nodes = list(self.G.nodes())
        remaining_nodes.sort(key=lambda n: self.G.degree(n), reverse=True)

        step = 0
        while remaining_nodes:
            step += 1
            node = remaining_nodes[0]

            best_color = None
            best_expected = float('inf')
            current_expected = self._expected_bad_events(coloration)

            print(f"Étape {step}: Fixation du nœud {node} (deg={self.G.degree(node)})")

            for candidate_color in range(self.k):
                coloration[node] = candidate_color
                future_expected = self._expected_bad_events(coloration)
                if future_expected < best_expected:
                    best_expected = future_expected
                    best_color = candidate_color
                coloration[node] = None

            coloration[node] = best_color
            remaining_nodes.pop(0)

            print(f"  → Couleur choisie : {best_color}")
            print(f"  → Espérance conflits avant : {current_expected:.4f}")
            print(f"  → Espérance conflits après : {best_expected:.4f}\n")

        conflicts = sum(1 for u, v in self.G.edges() if coloration[u] == coloration[v])
        success = conflicts == 0

        if success:
            print("Coloration valide trouvée de manière DÉTERMINISTE ! 🎉")
        else:
            print(f"Échec : {conflicts} conflits restants")

        return success, coloration

# La fonction oracle basée sur le code fourni
def oracle_lineaire(G: nx.Graph, coloration: Coloration, node: str) -> Dict[int, float]:
    """
    Oracle inspiré du code : utilise des résolutions de systèmes linéaires avec la matrice signless Laplacian modifiée.
    Scores non normalisés, typiquement entre 0 et 1 comme dans les exemples.
    Respecte les contraintes dures : score=0 si couleur interdite par un voisin.
    """
    nodes = list(G.nodes())
    n = len(nodes)
    node_to_idx = {nd: i for i, nd in enumerate(nodes)}
    idx_node = node_to_idx[node]

    # Construire la matrice entree : signless Laplacian (D + A)
    entree = np.zeros((n, n))
    for i in range(n):
        ni = nodes[i]
        entree[i, i] = G.degree(ni)
        for nj in G.neighbors(ni):
            j = node_to_idx[nj]
            entree[i, j] = 1

    # Modifier pour les nœuds colorés : forcer x_v = b_v en setting row to e_v
    for nd, col in coloration.items():
        if col is not None and nd != node:  # ignorer le nœud courant (puisqu'on le recolore)
            idx = node_to_idx[nd]
            entree[idx, :] = 0
            entree[idx, idx] = 1

    # Identifier les couleurs utilisées
    used_colors = {col for col in coloration.values() if col is not None}

    # Construire b_new pour les couleurs "nouvelles" (degrés sur non colorés, 0 sur colorés)
    b_new = np.zeros(n)
    for i in range(n):
        nd = nodes[i]
        if coloration.get(nd) is None and nd != node:  # exclure le nœud courant
            b_new[i] = G.degree(nd)
        # Note : pour le nœud courant, on ne met pas, car on teste son assignation

    # Résoudre pour b_new (si singular, utiliser lstsq)
    try:
        sol_new = np.linalg.solve(entree, b_new)
        new_score = sol_new[idx_node]
    except np.linalg.LinAlgError:
        sol_new, _, _, _ = np.linalg.lstsq(entree, b_new, rcond=None)
        new_score = sol_new[idx_node]

    # Pour chaque couleur c
    scores = {}
    for c in range(k):
        # Contraintes dures : si un voisin a déjà c, score=0
        forbidden = any(coloration.get(neigh) == c for neigh in G.neighbors(node) if coloration.get(neigh) is not None)
        if forbidden:
            scores[c] = 0.0
            continue

        if c in used_colors:
            # b_c = 1 sur nœuds colorés en c, 0 ailleurs
            b_c = np.zeros(n)
            for nd, col in coloration.items():
                if col == c:
                    b_c[node_to_idx[nd]] = 1
            try:
                sol_c = np.linalg.solve(entree, b_c)
                scores[c] = sol_c[idx_node]
            except np.linalg.LinAlgError:
                sol_c, _, _, _ = np.linalg.lstsq(entree, b_c, rcond=None)
                scores[c] = sol_c[idx_node]
        else:
            # Couleur non utilisée : utiliser le score "new"
            scores[c] = new_score

    # Pour éviter scores négatifs (si appear), clip à 0
    for c in scores:
        scores[c] = max(0.0, scores[c])

    return scores

# Exemple d'utilisation avec le graphe du code
graphe_dict = {
    'a': ['d', 'e', 'f', 'g'],
    'b': ['c', 'e', 'f'],
    'c': ['e', 'f', 'g', 'b'],
    'd': ['a', 'f'],
    'e': ['a', 'b', 'c', 'f', 'g'],
    'f': ['a', 'b', 'c', 'd', 'e', 'g'],
    'g': ['f', 'e', 'c', 'a']
}

G = nx.Graph(graphe_dict)

k = 5  # Comme dans le résultat du code

colorer = DeterministicLLLGraphColoring(G, k=k, oracle=oracle_lineaire)

success, final_coloration = colorer.color_deterministic()

print("Coloration finale :", final_coloration)