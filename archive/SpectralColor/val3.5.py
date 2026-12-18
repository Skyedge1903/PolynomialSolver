import numpy as np
import random
import multiprocessing as mp

def verifier_coloration(graphe, sortie):
    n = len(graphe)
    k = len(sortie)

    for v in range(n):
        couleurs = sum(sortie[c][v] for c in range(k))
        if couleurs != 1:
            print(f"Sommet {v+1} a {couleurs} couleurs")
            return False

    sommets = list(graphe.keys())
    for i, u in enumerate(sommets):
        for v in graphe[u]:
            j = sommets.index(v)
            for c in range(k):
                if sortie[c][i] == 1 and sortie[c][j] == 1:
                    print(f"Conflit : sommets {u} et {v} ont la couleur {c}")
                    return False

    print("Coloration valide")
    return True

def approx_solve(entree, sortie, num_iters=20):
    k, n = sortie.shape
    x = np.zeros_like(sortie)
    Diag = np.einsum('kii->ki', entree)
    Diag = np.where(Diag == 0, 1e-6, Diag)  # Avoid division by zero
    for _ in range(num_iters):
        Ax = np.einsum('kij,kj->ki', entree, x)
        offdiag_x = Ax - Diag * x
        x = (sortie - offdiag_x) / Diag
    return x

def coloring_process(graphe, vertices, adj_list, adj_matrix, degrees, k, queue, event):
    n = len(degrees)
    A = np.diag(degrees) + adj_matrix
    maxi = 0

    while not event.is_set():
        entree = np.tile(A, (k, 1, 1))
        sortie = np.tile(degrees, (k, 1)).astype(float)
        ordre = []

        for l in range(n):
            if l == 0:
                index_max, j = 0, 0
            else:
                solution = approx_solve(entree, sortie)
                assigned_mask = np.isin(np.arange(n), ordre)[np.newaxis, :]
                L = np.where((solution < 0) | assigned_mask, 0, solution)
                sums = np.sum(L, axis=1)
                not_full = np.where(sums != 0)[0]
                if len(not_full) == 0:
                    break
                if np.max(L) > 0.9:
                    i, j = np.where(L == L.max())
                    index_max, j = i[0], j[0]
                else :
                    prob = np.max(L[not_full], axis=1)
                    index_max = random.choices(not_full, weights=prob, k=1)[0]
                    max_val = np.max(L[index_max])
                    candidates = np.where(L[index_max] == max_val)[0]
                    j = np.random.choice(candidates)

            ordre.append(j)
            color_vec = (np.arange(k) == index_max).astype(float)
            sortie[:, j] = color_vec
            entree[:, j, :] = 0
            entree[:, j, j] = 1
            neighbors = np.array(adj_list[j])
            if len(neighbors) > 0:
                sortie[index_max, neighbors] = 0
                entree[index_max, neighbors, :] = 0
                entree[index_max, neighbors, neighbors] = 1

        current_sum = np.sum(sortie)
        if current_sum > maxi:
            maxi = current_sum
            print(maxi)
        if current_sum == n:
            print("Le graphe est " + str(k) + "-Colorable")
            sortie_list = [sortie[a].tolist() for a in range(k)]
            for a in range(k):
                print(sortie_list[a])
            queue.put((sortie_list, verifier_coloration(graphe, sortie_list)))
            event.set()
            return

if __name__ == "__main__":
    nb_edge = input().split()
    n = int(nb_edge[2])
    m = int(nb_edge[3])
    graphe = {str(i + 1): [] for i in range(n)}
    for _ in range(m):
        t = input().split()
        u, v = t[1], t[2]
        graphe[u].append(v)
        graphe[v].append(u)

    for i in graphe:
        print(i + " : " + str(graphe[i]))

    vertices = sorted(graphe.keys(), key=int)
    adj_list = [[int(neigh) - 1 for neigh in graphe[v]] for v in vertices]
    adj_matrix = np.zeros((n, n))
    for i in range(n):
        for j in adj_list[i]:
            adj_matrix[i, j] = 1
    degrees = np.array([len(adj_list[i]) for i in range(n)])
    k = 11

    num_processes = 8
    queue = mp.Queue()
    event = mp.Event()
    processes = []

    for _ in range(num_processes):
        p = mp.Process(target=coloring_process, args=(graphe, vertices, adj_list, adj_matrix, degrees, k, queue, event))
        p.start()
        processes.append(p)

    sortie_list, valid = queue.get()
    event.set()

    for p in processes:
        p.join()

    if valid:
        print("Solution found!")
    else:
        print("No valid solution found in this run.")