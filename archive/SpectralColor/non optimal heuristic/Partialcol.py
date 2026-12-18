import networkx as nx
import random
from typing import Dict, Set, List

# ----------------------------
# Lecteur DIMACS (console)
# ----------------------------
def read_dimacs_col_from_console() -> nx.Graph:
    header = input().strip()
    while header.startswith('c'):
        header = input().strip()

    parts = header.split()
    assert parts[0] == 'p' and parts[1] in ['edge', 'col']
    n_vertices = int(parts[2])
    n_edges = int(parts[3])

    G = nx.Graph()
    G.add_nodes_from(str(i + 1) for i in range(n_vertices))

    for _ in range(n_edges):
        line = input().strip()
        while line.startswith('c'):
            line = input().strip()
        t = line.split()
        assert t[0] == 'e'
        u, v = t[1], t[2]
        G.add_edge(u, v)

    print(f"\nGraphe chargé : {n_vertices} sommets, {n_edges} arêtes")
    return G


# ----------------------------
# Partialcol
# ----------------------------
class Partialcol:
    def __init__(self, G: nx.Graph, k: int, max_iters: int = 10_000_000,
                 tabu_tenure: int = 7, seed: int | None = None):
        self.G = G
        self.k = k
        self.max_iters = max_iters
        self.tabu_tenure = tabu_tenure
        self.rng = random.Random(seed)

        self.nodes = list(G.nodes())
        self.n = len(self.nodes)

        # Coloration : -1 = non coloré, 0..k-1 = couleur
        self.coloration: Dict[str, int] = {v: -1 for v in self.nodes}

        # Ensembles indépendants (couleurs)
        self.color_classes: List[Set[str]] = [set() for _ in range(k)]

        # Sommets non colorés
        self.uncolored: Set[str] = set(self.nodes)

        # Tabu : sommet → itération où il peut être décoloré à nouveau
        self.tabu: Dict[str, int] = {}

        self.iter = 0
        self.best_colored = 0
        self.best_coloration = self.coloration.copy()

    def _can_add_to_color(self, v: str, c: int) -> bool:
        """Vérifie si v peut être ajouté à la couleur c sans conflit"""
        return all(u not in self.color_classes[c] for u in self.G.neighbors(v))

    def _add_to_color(self, v: str, c: int):
        self.coloration[v] = c
        self.color_classes[c].add(v)
        self.uncolored.remove(v)

    def _remove_from_color(self, v: str):
        c = self.coloration[v]
        if c != -1:
            self.color_classes[c].remove(v)
            self.coloration[v] = -1
            self.uncolored.add(v)

    def solve(self) -> tuple[bool, int, Dict[str, int]]:
        print(f"Début Partialcol avec k={self.k} couleurs...")

        while self.uncolored and self.iter < self.max_iters:
            self.iter += 1

            # Phase 1 : essayer de colorer un sommet non coloré
            colored_something = False
            candidates = list(self.uncolored)

            # On préfère les sommets avec le moins de couleurs possibles (DSAT-like)
            possible_colors_count = {}
            for v in candidates:
                count = sum(1 for c in range(self.k) if self._can_add_to_color(v, c))
                possible_colors_count[v] = count

            # Trier par nombre de couleurs possibles (ascendant), puis degré descendant
            candidates.sort(key=lambda v: (possible_colors_count[v], -self.G.degree(v)))

            for v in candidates:
                available_colors = [c for c in range(self.k) if self._can_add_to_color(v, c)]
                if available_colors:
                    c = self.rng.choice(available_colors)  # ou max size, ou random
                    self._add_to_color(v, c)
                    colored_something = True

                    # Mise à jour du meilleur
                    current_colored = self.n - len(self.uncolored)
                    if current_colored > self.best_colored:
                        self.best_colored = current_colored
                        self.best_coloration = self.coloration.copy()
                        print(f"[It {self.iter:,}] Sommets colorés : {current_colored}/{self.n}")

                    break  # on recommence avec un de moins

            # Si on n'a rien coloré → phase tabou : décolorer un sommet pour libérer
            if not colored_something:
                # Choisir un sommet à décolorer (pas tabou)
                possible_to_remove = [v for v in self.nodes if self.coloration[v] != -1
                                      and self.tabu.get(v, -1) <= self.iter]

                if not possible_to_remove:
                    # Tous tabous → forcer le moins récemment tabou
                    v = min(self.nodes, key=lambda x: self.tabu.get(x, -1) if self.coloration[x] != -1 else -999)
                else:
                    # Stratégie : décolorer un sommet dans une classe pleine, ou aléatoire
                    v = self.rng.choice(possible_to_remove)

                self._remove_from_color(v)
                self.tabu[v] = self.iter + self.tabu_tenure + self.rng.randint(0, 3)

            # Affichage périodique
            if self.iter % 500_000 == 0:
                colored = self.n - len(self.uncolored)
                print(f"[It {self.iter:,}] Sommets colorés : {colored}/{self.n} (meilleur: {self.best_colored})")

        success = len(self.uncolored) == 0
        final_coloration = self.best_coloration if success else self.coloration

        print("\n" + "="*60)
        if success:
            print(f"SOLUTION VALIDE COMPLÈTE avec {self.k} couleurs trouvée en {self.iter:,} itérations !")
        else:
            print(f"Échec : {len(self.uncolored)} sommets non colorés. Meilleur : {self.best_colored}/{self.n}")
        print("="*60)

        return success, self.k, final_coloration


# ----------------------------
# Utilisation
# ----------------------------
if __name__ == "__main__":
    G = read_dimacs_col_from_console()

    # Pour queen10_10 → χ = 11
    k_target = 11

    partialcol = Partialcol(
        G=G,
        k=k_target,
        max_iters=20_000_000,
        tabu_tenure=7,
        seed=42  # Change le seed pour différentes runs
    )

    found, nb_colors, coloration = partialcol.solve()

    print("\nColoration finale :")
    colors_used = {coloration[v] for v in G.nodes() if coloration[v] != -1}
    print(f"Couleurs utilisées : {sorted(colors_used)} (total: {len(colors_used)})")

    for v in sorted(G.nodes(), key=lambda x: int(x)):
        col = coloration[v]
        print(f"  {v} → couleur {col if col != -1 else 'NON COLORÉ'}")

    # Vérification finale
    valid = True
    for u, v in G.edges():
        cu = coloration[u]
        cv = coloration[v]
        if cu != -1 and cv != -1 and cu == cv:
            valid = False
            break
    print("\nVérification :", "Coloration VALIDE" if valid else "CONFLITS détectés !")