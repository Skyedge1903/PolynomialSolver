import networkx as nx
import numpy as np
from typing import Dict, Optional, Tuple, Callable

# ----------------------------
# Types
# ----------------------------

Coloration = Dict[str, Optional[int]]
Oracle = Callable[[nx.Graph, Coloration, str, int], Dict[int, float]]


# ----------------------------
# Lecteur DIMACS (console)
# ----------------------------

def read_dimacs_col_from_console() -> nx.Graph:
    header = input().strip()
    while header.startswith('c'):
        header = input().strip()

    parts = header.split()
    assert parts[0] == 'p' and parts[1] == 'edge'
    n_vertices = int(parts[2])
    n_edges = int(parts[3])

    graphe = {str(i + 1): [] for i in range(n_vertices)}

    for _ in range(n_edges):
        line = input().strip()
        while line.startswith('c'):
            line = input().strip()
        t = line.split()
        assert t[0] == 'e'
        u, v = t[1], t[2]
        graphe[u].append(v)
        graphe[v].append(u)

    print(f"\nGraphe chargé : {n_vertices} sommets, {n_edges} arêtes")
    return nx.Graph(graphe)


# ----------------------------
# Oracle linéaire (corrigé)
# ----------------------------

def oracle_lineaire(
    G: nx.Graph,
    coloration: Coloration,
    node: str,
    k: int
) -> Dict[int, float]:
    nodes = list(G.nodes())
    n = len(nodes)
    idx = {v: i for i, v in enumerate(nodes)}
    i_node = idx[node]

    # Signless Laplacian : D + A
    M = np.zeros((n, n))
    for u in nodes:
        i = idx[u]
        M[i, i] = G.degree(u)
        for v in G.neighbors(u):
            M[i, idx[v]] = 1

    # Forcer les nœuds déjà colorés (sauf node)
    for u, c in coloration.items():
        if c is not None and u != node:
            i = idx[u]
            M[i, :] = 0
            M[i, i] = 1

    used_colors = {c for c in coloration.values() if c is not None}

    # b_new : "nouvelle couleur"
    b_new = np.zeros(n)
    for u in nodes:
        if coloration[u] is None and u != node:
            b_new[idx[u]] = G.degree(u)

    try:
        sol_new = np.linalg.solve(M, b_new)
    except np.linalg.LinAlgError:
        sol_new, _, _, _ = np.linalg.lstsq(M, b_new, rcond=None)

    new_score = max(0.0, sol_new[i_node])

    scores: Dict[int, float] = {}

    for c in range(k):
        # Contrainte dure
        if any(coloration[v] == c for v in G.neighbors(node)):
            scores[c] = 0.0
            continue

        if c not in used_colors:
            scores[c] = new_score
            continue

        b_c = np.zeros(n)
        for u, col in coloration.items():
            if col == c:
                b_c[idx[u]] = 1

        try:
            sol_c = np.linalg.solve(M, b_c)
        except np.linalg.LinAlgError:
            sol_c, _, _, _ = np.linalg.lstsq(M, b_c, rcond=None)

        scores[c] = max(0.0, sol_c[i_node])

    return scores


# ----------------------------
# Algorithme LLL déterministe
# ----------------------------

class DeterministicLLLGraphColoring:
    def __init__(
        self,
        G: nx.Graph,
        k: int,
        oracle: Oracle
    ):
        self.G = G
        self.k = k
        self.oracle = oracle

    def _expected_conflicts(self, coloration: Coloration) -> float:
        expected = 0.0

        for u, v in self.G.edges():
            cu, cv = coloration[u], coloration[v]

            if cu is not None and cv is not None:
                expected += float(cu == cv)
                continue

            if cu is not None:
                p = self.oracle(self.G, coloration, v, self.k)
                s = sum(p.values())
                expected += p.get(cu, 0.0) / s if s > 0 else 1 / self.k

            elif cv is not None:
                p = self.oracle(self.G, coloration, u, self.k)
                s = sum(p.values())
                expected += p.get(cv, 0.0) / s if s > 0 else 1 / self.k

            else:
                pu = self.oracle(self.G, coloration, u, self.k)
                pv = self.oracle(self.G, coloration, v, self.k)
                su, sv = sum(pu.values()), sum(pv.values())
                if su > 0 and sv > 0:
                    expected += sum(
                        (pu[c] / su) * (pv[c] / sv) for c in range(self.k)
                    )
                else:
                    expected += 1 / self.k

        return expected

    def color(self) -> Tuple[bool, Coloration]:
        coloration: Coloration = {v: None for v in self.G.nodes()}
        order = sorted(self.G.nodes(), key=lambda v: self.G.degree(v), reverse=True)

        for step, v in enumerate(order, 1):
            base = self._expected_conflicts(coloration)
            best_color, best_val = None, float('inf')

            print(f"Étape {step} – fixation du sommet {v} (deg={self.G.degree(v)})")

            for c in range(self.k):
                coloration[v] = c
                val = self._expected_conflicts(coloration)
                if val < best_val:
                    best_val, best_color = val, c
                coloration[v] = None

            coloration[v] = best_color

            print(f"  → Couleur : {best_color}")
            print(f"  → Espérance avant : {base:.4f}")
            print(f"  → Espérance après : {best_val:.4f}\n")

        conflicts = sum(
            1 for u, v in self.G.edges() if coloration[u] == coloration[v]
        )

        if conflicts == 0:
            print("Coloration valide trouvée (déterministe).")
            return True, coloration

        print(f"Échec : {conflicts} conflits restants.")
        return False, coloration


# ----------------------------
# Exemple d'utilisation
# ----------------------------

if __name__ == "__main__":

    G = read_dimacs_col_from_console()
    k = 5

    solver = DeterministicLLLGraphColoring(G, k, oracle_lineaire)
    ok, col = solver.color()

    print("Coloration finale :", col)
