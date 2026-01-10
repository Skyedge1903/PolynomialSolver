import numpy as np
import random
import multiprocessing as mp
import os
import time

# ============================================================
# Vérification de la coloration
# ============================================================
def verifier_coloration(adj_list, coloration):
    """
    coloration : np.ndarray shape (k, n), binary 0/1
    """
    k, n = coloration.shape
    # Chaque sommet a exactement une couleur
    if not np.all(np.sum(coloration, axis=0) == 1):
        return False
    # Vérification des conflits
    for u in range(n):
        for v in adj_list[u]:
            if np.any(coloration[:, u] & coloration[:, v]):
                return False
    return True

# ============================================================
# Greedy coloring
# ============================================================
def greedy_color(adj_list, order, max_k=None):
    n = len(adj_list)
    coloring = np.full(n, -1, dtype=int)
    for v in order:
        used = set(coloring[u] for u in adj_list[v] if coloring[u] != -1)
        c = 0
        while c in used:
            c += 1
        if max_k is not None and c >= max_k:
            return None
        coloring[v] = c
    return coloring

# ============================================================
# TabuCol heuristic
# ============================================================
def tabu_col(adj_list, k, initial_coloring, max_iters=10000):
    n = len(adj_list)
    coloring = initial_coloring.copy()
    # Compute conflicts
    def num_conflicts():
        conf = 0
        for u in range(n):
            for v in adj_list[u]:
                if v > u and coloring[u] == coloring[v]:
                    conf += 1
        return conf
    current_conf = num_conflicts()
    best_conf = current_conf
    # Tabu matrix: tabu[v, c] = iteration when it becomes non-tabu
    tabu = np.zeros((n, k), dtype=int)
    iter = 0
    while current_conf > 0 and iter < max_iters:
        iter += 1
        candidates = []
        aspiration_candidates = []
        # Find conflicted vertices
        conflicted = set()
        for u in range(n):
            for v in adj_list[u]:
                if coloring[u] == coloring[v]:
                    conflicted.add(u)
                    conflicted.add(v)
        for v in conflicted:
            old_c = coloring[v]
            conf_v = sum(coloring[u] == old_c for u in adj_list[v])
            for new_c in range(k):
                if new_c == old_c:
                    continue
                new_conf = sum(coloring[u] == new_c for u in adj_list[v])
                delta = new_conf - conf_v
                is_tabu = (tabu[v, new_c] > iter)
                if not is_tabu:
                    candidates.append((delta, v, new_c))
                else:
                    # Aspiration check
                    if current_conf + delta < best_conf:
                        aspiration_candidates.append((delta, v, new_c))
        # Prefer non-tabu
        used_candidates = candidates if candidates else aspiration_candidates
        if not used_candidates:
            break  # Stuck
        # Find min delta
        min_delta = min(d[0] for d in used_candidates)
        best_moves = [d for d in used_candidates if d[0] == min_delta]
        # Choose random among best
        _, best_v, best_c = random.choice(best_moves)
        # Apply move
        old_c = coloring[best_v]
        coloring[best_v] = best_c
        # Update tabu
        tenure = int(0.6 * current_conf) + random.randint(0, 9)
        tabu[best_v, old_c] = iter + tenure
        # Update conf
        current_conf += min_delta
        if current_conf < best_conf:
            best_conf = current_conf
            print(f"[PID {os.getpid()}] Progression : conflits {best_conf}")
    if current_conf == 0:
        return coloring
    return None

# ============================================================
# Processus de coloration
# ============================================================
def coloring_process(adj_list, k, queue, stop_event):
    # Seeds indépendants
    seed = os.getpid() ^ int(time.time())
    random.seed(seed)
    np.random.seed(seed)
    n = len(adj_list)
    while not stop_event.is_set():
        # Ordre aléatoire pour greedy
        order = np.random.permutation(n)
        greedy_coloring = greedy_color(adj_list, order)
        if greedy_coloring is None:
            continue
        used_colors = np.max(greedy_coloring) + 1
        initial_coloring = greedy_coloring.copy()
        if used_colors > k:
            # Réassigner les couleurs excédentaires
            for v in range(n):
                if initial_coloring[v] >= k:
                    initial_coloring[v] = random.randint(0, k - 1)
        else:
            # Vérifier si valide (devrait l'être)
            b = np.zeros((k, n), dtype=int)
            for v in range(n):
                b[initial_coloring[v], v] = 1
            if verifier_coloration(adj_list, b):
                queue.put(b)
                stop_event.set()
                return
        # Améliorer avec TabuCol
        solution_coloring = tabu_col(adj_list, k, initial_coloring)
        if solution_coloring is not None:
            b = np.zeros((k, n), dtype=int)
            for v in range(n):
                b[solution_coloring[v], v] = 1
            if verifier_coloration(adj_list, b):
                queue.put(b)
                stop_event.set()
                return

# ============================================================
# Main
# ============================================================
if __name__ == "__main__":
    # Lecture du graphe
    header = input().split()
    n = int(header[2])
    m = int(header[3])
    adj_list = [[] for _ in range(n)]
    for _ in range(m):
        _, u, v = input().split()
        u = int(u) - 1
        v = int(v) - 1
        adj_list[u].append(v)
        adj_list[v].append(u)
    k = 11
    num_processes = mp.cpu_count() - 1
    queue = mp.Queue()
    stop_event = mp.Event()
    processes = []
    for _ in range(num_processes):
        p = mp.Process(
            target=coloring_process,
            args=(adj_list, k, queue, stop_event)
        )
        p.start()
        processes.append(p)
    try:
        solution = queue.get()
        print("\nSolution trouvée :")
        for c in range(k):
            print(solution[c].astype(int).tolist())
        print("\nColoration valide.")
    except:
        print("\nAucune solution trouvée dans le temps imparti.")
    stop_event.set()
    for p in processes:
        p.join()