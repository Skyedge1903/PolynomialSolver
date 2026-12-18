import networkx as nx
from typing import Dict, Optional, Tuple

# ----------------------------
# Types
# ----------------------------
Coloration = Dict[str, Optional[int]]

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
# Algorithme RLF classique
# ----------------------------
class RLF:
    def __init__(self, G: nx.Graph):
        self.G = G
        self.coloration: Coloration = {v: None for v in G.nodes()}
        self.k = 0

    def color(self) -> Tuple[int, Coloration]:
        remaining = set(self.G.nodes())
        color_id = 0

        while remaining:
            # Construire un stable set maximal
            stable_set = set()

            # Sélectionner le sommet de degré maximal parmi remaining
            degrees = {v: self._remaining_degree(v, remaining) for v in remaining}
            if not degrees:
                break
            v_max = max(degrees, key=degrees.get)

            stable_set.add(v_max)
            self.coloration[v_max] = color_id

            # Ensemble candidat pour cette couleur
            candidates = remaining - {v_max} - set(self.G.neighbors(v_max))

            while candidates:
                # Pour chaque candidat, compter combien de voisins il a dans remaining
                degrees = {v: self._remaining_degree(v, candidates) for v in candidates}
                # Choisir celui qui minimise la connexion avec les autres candidats (RLF standard)
                v_choice = min(degrees, key=degrees.get)
                stable_set.add(v_choice)
                self.coloration[v_choice] = color_id
                # Mettre à jour les candidats : enlever v_choice et ses voisins
                candidates -= {v_choice} | set(self.G.neighbors(v_choice))

            # Retirer les sommets colorés du reste
            remaining -= stable_set
            print(f"Couleur {color_id} : {sorted(stable_set)}")
            color_id += 1

        self.k = color_id
        return self.k, self.coloration

    def _remaining_degree(self, v: str, subset: set) -> int:
        """Nombre de voisins non encore colorés dans subset"""
        return sum(1 for u in self.G.neighbors(v) if u in subset)

# ----------------------------
# Exemple d'utilisation
# ----------------------------
if __name__ == "__main__":
    G = read_dimacs_col_from_console()
    solver = RLF(G)
    nb_colors, col = solver.color()

    print(f"\nNombre de couleurs utilisé : {nb_colors}")
    print("Coloration finale :")
    for v in sorted(G.nodes()):
        print(f"  {v} -> {col[v]}")
