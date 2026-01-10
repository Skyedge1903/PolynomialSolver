import networkx as nx
from pysat.solvers import Glucose4  # Plus rapide que Glucose3 !

# ----------------------------
# Lecteur DIMACS (inchangé)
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
# Solveur exact SAT optimisé
# ----------------------------
def exact_coloring_sat_optimized(G: nx.Graph, k: int):
    nodes = sorted(G.nodes(), key=lambda x: int(x))
    n = len(nodes)
    node_to_idx = {node: i for i, node in enumerate(nodes)}

    total_vars = n * k
    clauses = []

    # 1. Chaque sommet a au moins une couleur
    for i in range(n):
        clauses.append([i * k + c + 1 for c in range(k)])

    # 2. Sommets adjacents : couleurs différentes
    for u, v in G.edges():
        i = node_to_idx[u]
        j = node_to_idx[v]
        for c in range(k):
            vu = i * k + c + 1
            vv = j * k + c + 1
            clauses.append([-vu, -vv])

    # 3. Symmetry breaking : les couleurs sont utilisées dans l'ordre croissant
    # (couleur c+1 utilisée seulement si couleur c l'est au moins une fois)
    for c in range(k - 1):
        used_c = [i * k + c + 1 for i in range(n)]  # variables pour couleur c
        used_cp1 = [i * k + (c + 1) + 1 for i in range(n)]
        # Si une variable de c+1 est vraie → au moins une de c doit l'être
        for var_cp1 in used_cp1:
            clauses.append([-var_cp1] + used_c)

    # Résolution
    solver = Glucose4()  # Plus performant que Glucose3
    for clause in clauses:
        solver.add_clause(clause)

    real_clauses = len(clauses)
    print(f"Test optimisé de {k}-colorabilité avec {real_clauses} clauses et {total_vars} variables...")

    if solver.solve():
        model = set(solver.get_model())
        coloration = {}
        for i in range(n):
            for c in range(k):
                var = i * k + c + 1
                if var in model:
                    coloration[nodes[i]] = c
                    break
        solver.delete()
        return True, coloration
    else:
        solver.delete()
        return False, None


# ----------------------------
# Utilisation
# ----------------------------
if __name__ == "__main__":
    G = read_dimacs_col_from_console()

    k_exact = 10

    success, coloration = exact_coloring_sat_optimized(G, k_exact)

    if success:
        print(f"\nColoration valide trouvée avec exactement {k_exact} couleurs !")
        colors_used = set(coloration.values())
        print(f"Couleurs utilisées : {sorted(colors_used)} (total: {len(colors_used)})")

        print("\nColoration finale :")
        for v in sorted(G.nodes(), key=lambda x: int(x)):
            print(f"  {v} → couleur {coloration[v]}")

        valid = all(coloration[u] != coloration[v] for u, v in G.edges())
        print("\nVérification :", "Coloration VALIDE" if valid else "ERREUR")
    else:
        print(f"\nAucune {k_exact}-coloration trouvée.")