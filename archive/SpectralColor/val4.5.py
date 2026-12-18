import numpy as np
import random
import multiprocessing as mp
import os
import time

# ============================================================
# Vérification de la coloration
# ============================================================

def verifier_coloration(adj_list, coloration, tol=1e-6):
    """
    coloration : np.ndarray shape (k, n), valeurs réelles
    """

    k, n = coloration.shape

    # Projection sur une vraie coloration binaire
    bin_col = np.zeros_like(coloration, dtype=np.int8)
    max_idx = np.argmax(coloration, axis=0)
    bin_col[max_idx, np.arange(n)] = 1

    # Chaque sommet a exactement une couleur
    if not np.all(np.sum(bin_col, axis=0) == 1):
        return False

    # Vérification des conflits
    for u in range(n):
        for v in adj_list[u]:
            if np.any(bin_col[:, u] & bin_col[:, v]):
                return False

    return True



# ============================================================
# Solveur itératif type Jacobi (relaxation)
# ============================================================

def approx_solve(Ak, b, x0=None, max_iters=20, tol=1e-6):
    """
    Résout approximativement Ak x = b en utilisant une méthode de Jacobi vectorisée.
    """
    k, n = b.shape
    x = np.zeros_like(b) if x0 is None else x0.copy()

    Diag = np.einsum('kii->ki', Ak)
    Diag = np.where(Diag == 0, 1e-6, Diag)

    for _ in range(max_iters):
        Ax = np.einsum('kij,kj->ki', Ak, x)
        x_new = (b - (Ax - Diag * x)) / Diag

        # Critère de convergence rapide (norme infinie relative)
        if np.max(np.abs(x_new - x)) < tol:
            x = x_new
            break
        x = x_new

    return x


# ============================================================
# Processus de coloration
# ============================================================

def coloring_process(adj_list, A_base, degrees, k, queue, stop_event):
    """
    Processus indépendant de recherche de coloration
    """

    # Seeds indépendants
    seed = os.getpid() ^ int(time.time())
    random.seed(seed)
    np.random.seed(seed)

    n = len(degrees)
    best_score = 0

    while not stop_event.is_set():

        # Initialisation
        Ak = np.tile(A_base, (k, 1, 1))
        b = np.tile(degrees, (k, 1)).astype(float)

        assigned = np.zeros(n, dtype=bool)

        # --- Choix forcé du premier nœud ---
        first_node = np.argmax(degrees)
        first_step = True

        ordre = []

        for _ in range(n):

            x = approx_solve(Ak, b)
            x_masked = np.where((x < 0.666) | assigned[np.newaxis, :], 0, x)

            if first_step:
                v = first_node

                # Choix de la meilleure couleur pour ce nœud
                c = np.argmax(x_masked[:, v])

                first_step = False
            else:
                sums = np.sum(x_masked, axis=1)
                valid_colors = np.where(sums > 0)[0]

                if len(valid_colors) == 0:
                    break

                max_val = np.max(x_masked)

                if max_val > np.mean(x_masked) + 2 * np.std(x_masked) or max_val > 0.98:
                    c, v = np.unravel_index(np.argmax(x_masked), x_masked.shape)
                else:
                    # Calcul des poids : max(couleur) / sum(couleur)
                    max_vals = np.max(x_masked[valid_colors], axis=1)
                    sum_vals = np.sum(x_masked[valid_colors], axis=1)

                    # Sécurité numérique
                    weights = np.where(sum_vals > 0, max_vals / sum_vals, 0.0)

                    # Normalisation comme avant
                    if weights.sum() == 0:
                        weights = np.ones_like(weights) / len(weights)
                    else:
                        weights /= weights.sum()

                    c = np.random.choice(valid_colors, p=weights)

                    candidates = np.where(x_masked[c] == np.max(x_masked[c]))[0]
                    v = candidates[np.argmax(degrees[candidates])]

            ordre.append(int(v))

            # Affectation
            assigned[v] = True
            b[:, v] = 0
            b[c, v] = 1

            # Mise à jour des contraintes
            Ak[:, v, :] = 0
            Ak[:, v, v] = 1

            for u in adj_list[v]:
                b[c, u] = 0
                Ak[c, u, :] = 0
                Ak[c, u, u] = 1

        score = int(np.sum(b))

        if score > best_score:
            best_score = score
            print(ordre)
            # print(np.argsort(degrees)[::-1])
            print(f"[PID {os.getpid()}] Progression : {best_score}/{n}")

        if score == n:
            if verifier_coloration(adj_list, b):
                queue.put(b.copy())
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

    degrees = np.array([len(adj_list[i]) for i in range(n)], dtype=float)

    # Matrice de base A = D + Adj
    A = np.diag(degrees)
    for i in range(n):
        for j in adj_list[i]:
            A[i, j] = 1

    k = 11
    num_processes = mp.cpu_count() - 1

    queue = mp.Queue()
    stop_event = mp.Event()
    processes = []

    for _ in range(num_processes):
        p = mp.Process(
            target=coloring_process,
            args=(adj_list, A, degrees, k, queue, stop_event)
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