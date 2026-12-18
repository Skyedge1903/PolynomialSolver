from __future__ import annotations

import time
import numpy as np
from numba import njit


# ============================================================
# Utilitaires
# ============================================================

def vertex_id(r: int, c: int, n: int) -> int:
    return r * n + c


# ============================================================
# Phase 1 : énumération rapide de toutes les solutions N-Queens
# ============================================================

def enumerate_n_queens_all(n: int) -> list[list[int]]:
    solutions: list[list[int]] = []
    mask_all = (1 << n) - 1
    cols = [-1] * n

    def dfs(row: int, used_cols: int, used_d1: int, used_d2: int) -> None:
        if row == n:
            solutions.append(cols.copy())
            return

        free = mask_all & ~(used_cols | used_d1 | used_d2)
        while free:
            bit = free & -free
            free ^= bit
            c = bit.bit_length() - 1
            cols[row] = c
            dfs(
                row + 1,
                used_cols | bit,
                ((used_d1 | bit) << 1) & mask_all,
                (used_d2 | bit) >> 1,
            )
            cols[row] = -1

    dfs(0, 0, 0, 0)
    return solutions


# ============================================================
# Précomputation sparse pour la phase 2
# ============================================================

def build_phase2_data(queen_solutions: list[list[int]], n: int):
    n_solutions = len(queen_solutions)
    n_vertices = n * n

    # sol_cells[sid, k] = les n cases couvertes par la solution sid
    sol_cells = np.empty((n_solutions, n), dtype=np.int32)

    # count[v] = nombre de solutions couvrant la case v
    count = np.zeros(n_vertices, dtype=np.int32)

    for sid, order in enumerate(queen_solutions):
        for r, c in enumerate(order):
            v = vertex_id(r, c, n)
            sol_cells[sid, r] = v
            count[v] += 1

    max_cell_deg = int(count.max()) if n_vertices > 0 else 0

    # cell_solutions[v, i] = sid des solutions couvrant v
    cell_solutions = np.full((n_vertices, max_cell_deg), -1, dtype=np.int32)
    fill = np.zeros(n_vertices, dtype=np.int32)

    for sid in range(n_solutions):
        for k in range(n):
            v = sol_cells[sid, k]
            p = fill[v]
            cell_solutions[v, p] = sid
            fill[v] += 1

    return sol_cells, cell_solutions, fill


# ============================================================
# Helpers Numba
# ============================================================

@njit(cache=True, inline="always")
def count_uncovered(covered: np.ndarray) -> int:
    s = 0
    for i in range(covered.shape[0]):
        if covered[i] == 0:
            s += 1
    return s


@njit(cache=True)
def choose_best_cell(
    covered: np.ndarray,
    active_count: np.ndarray,
) -> int:
    best_v = -1
    best_c = 10**9
    for v in range(covered.shape[0]):
        if covered[v] == 0:
            c = active_count[v]
            if c < best_c:
                best_c = c
                best_v = v
                if c <= 1:
                    return v
    return best_v


@njit(cache=True)
def has_empty_uncovered_column(
    covered: np.ndarray,
    active_count: np.ndarray,
) -> bool:
    for v in range(covered.shape[0]):
        if covered[v] == 0 and active_count[v] == 0:
            return True
    return False


@njit(cache=True)
def collect_candidates(
    v: int,
    cell_solutions: np.ndarray,
    cell_fill: np.ndarray,
    alive: np.ndarray,
    out: np.ndarray,
) -> int:
    cnt = 0
    lim = cell_fill[v]
    for i in range(lim):
        sid = cell_solutions[v, i]
        if sid >= 0 and alive[sid] != 0:
            out[cnt] = sid
            cnt += 1
    return cnt


@njit(cache=True)
def candidate_score(
    sid: int,
    sol_cells: np.ndarray,
    active_count: np.ndarray,
    covered: np.ndarray,
    n: int,
) -> int:
    # Plus petit = plus contraint
    s = 0
    for k in range(n):
        v = sol_cells[sid, k]
        if covered[v] == 0:
            s += active_count[v]
    return s


@njit(cache=True)
def sort_candidates(
    cand: np.ndarray,
    cnt: int,
    sol_cells: np.ndarray,
    active_count: np.ndarray,
    covered: np.ndarray,
    n: int,
) -> None:
    scores = np.empty(cnt, dtype=np.int32)
    for i in range(cnt):
        scores[i] = candidate_score(cand[i], sol_cells, active_count, covered, n)

    for i in range(cnt):
        best = i
        for j in range(i + 1, cnt):
            if scores[j] < scores[best]:
                best = j
        if best != i:
            tmp = cand[i]
            cand[i] = cand[best]
            cand[best] = tmp

            ts = scores[i]
            scores[i] = scores[best]
            scores[best] = ts


# ============================================================
# Application / rollback journalisé
# ============================================================

@njit(cache=True)
def apply_choice(
    sid: int,
    sol_cells: np.ndarray,
    cell_solutions: np.ndarray,
    cell_fill: np.ndarray,
    alive: np.ndarray,
    covered: np.ndarray,
    active_count: np.ndarray,
    removed_log: np.ndarray,
    removed_top_box: np.ndarray,
    dec_log: np.ndarray,
    dec_top_box: np.ndarray,
    n: int,
) -> bool:
    """
    Choisit la solution sid.

    removed_log stocke les solutions désactivées.
    dec_log stocke les cases dont active_count a été décrémenté.
    Le rollback se fait uniquement via les logs.
    """
    # conflit direct : une case déjà couverte
    for k in range(n):
        v = sol_cells[sid, k]
        if covered[v] != 0:
            return False

    removed_top0 = removed_top_box[0]
    dec_top0 = dec_top_box[0]

    # couvrir les n cases de sid
    for k in range(n):
        covered[sol_cells[sid, k]] = 1

    # désactiver toutes les solutions en conflit
    for k in range(n):
        v = sol_cells[sid, k]
        lim = cell_fill[v]

        for i in range(lim):
            other = cell_solutions[v, i]
            if other < 0 or alive[other] == 0:
                continue

            alive[other] = 0
            removed_log[removed_top_box[0]] = other
            removed_top_box[0] += 1

            # cette solution ne contribue plus à aucune case non couverte
            for t in range(n):
                vv = sol_cells[other, t]
                if covered[vv] == 0:
                    active_count[vv] -= 1
                    dec_log[dec_top_box[0]] = vv
                    dec_top_box[0] += 1

    # prune immédiat
    if has_empty_uncovered_column(covered, active_count):
        # rollback inline
        for p in range(dec_top_box[0] - 1, dec_top0 - 1, -1):
            vv = dec_log[p]
            active_count[vv] += 1
        dec_top_box[0] = dec_top0

        for p in range(removed_top_box[0] - 1, removed_top0 - 1, -1):
            other = removed_log[p]
            alive[other] = 1
        removed_top_box[0] = removed_top0

        for k in range(n):
            covered[sol_cells[sid, k]] = 0

        return False

    return True


@njit(cache=True)
def rollback_choice(
    sid: int,
    sol_cells: np.ndarray,
    alive: np.ndarray,
    covered: np.ndarray,
    active_count: np.ndarray,
    removed_log: np.ndarray,
    removed_top_box: np.ndarray,
    removed_top0: int,
    dec_log: np.ndarray,
    dec_top_box: np.ndarray,
    dec_top0: int,
    n: int,
) -> None:
    for p in range(dec_top_box[0] - 1, dec_top0 - 1, -1):
        vv = dec_log[p]
        active_count[vv] += 1
    dec_top_box[0] = dec_top0

    for p in range(removed_top_box[0] - 1, removed_top0 - 1, -1):
        other = removed_log[p]
        alive[other] = 1
    removed_top_box[0] = removed_top0

    for k in range(n):
        covered[sol_cells[sid, k]] = 0


# ============================================================
# Recherche principale
# ============================================================

@njit(cache=True)
def search_exact_cover(
    depth: int,
    n: int,
    sol_cells: np.ndarray,
    cell_solutions: np.ndarray,
    cell_fill: np.ndarray,
    alive: np.ndarray,
    covered: np.ndarray,
    active_count: np.ndarray,
    chosen: np.ndarray,
    results: np.ndarray,
    result_count: np.ndarray,
    max_results: int,
    removed_log: np.ndarray,
    removed_top_box: np.ndarray,
    dec_log: np.ndarray,
    dec_top_box: np.ndarray,
) -> None:
    if result_count[0] >= max_results:
        return

    rem = count_uncovered(covered)

    if rem == 0:
        if depth == n:
            idx = result_count[0]
            for i in range(n):
                results[idx, i] = chosen[i]
            result_count[0] += 1
        return

    if depth >= n:
        return

    if rem != (n - depth) * n:
        return

    v = choose_best_cell(covered, active_count)
    if v < 0:
        return

    cand = np.empty(sol_cells.shape[0], dtype=np.int32)
    cnt = collect_candidates(v, cell_solutions, cell_fill, alive, cand)
    if cnt <= 0:
        return

    sort_candidates(cand, cnt, sol_cells, active_count, covered, n)

    for i in range(cnt):
        if result_count[0] >= max_results:
            return

        sid = cand[i]
        if alive[sid] == 0:
            continue

        removed_top0 = removed_top_box[0]
        dec_top0 = dec_top_box[0]

        ok = apply_choice(
            sid,
            sol_cells,
            cell_solutions,
            cell_fill,
            alive,
            covered,
            active_count,
            removed_log,
            removed_top_box,
            dec_log,
            dec_top_box,
            n,
        )
        if not ok:
            continue

        chosen[depth] = sid

        search_exact_cover(
            depth + 1,
            n,
            sol_cells,
            cell_solutions,
            cell_fill,
            alive,
            covered,
            active_count,
            chosen,
            results,
            result_count,
            max_results,
            removed_log,
            removed_top_box,
            dec_log,
            dec_top_box,
        )

        chosen[depth] = -1

        rollback_choice(
            sid,
            sol_cells,
            alive,
            covered,
            active_count,
            removed_log,
            removed_top_box,
            removed_top0,
            dec_log,
            dec_top_box,
            dec_top0,
            n,
        )


# ============================================================
# API Python
# ============================================================

def find_n_coloration_from_precomputed_solutions_numba(
    queen_solutions: list[list[int]],
    n: int,
    max_results: int = 1,
) -> list[list[int]]:
    start = time.time()

    sol_cells, cell_solutions, cell_fill = build_phase2_data(queen_solutions, n)

    n_solutions = len(queen_solutions)
    n_vertices = n * n

    alive = np.ones(n_solutions, dtype=np.uint8)
    covered = np.zeros(n_vertices, dtype=np.uint8)
    active_count = cell_fill.copy()

    chosen = np.full(n, -1, dtype=np.int32)
    results = np.full((max_results, n), -1, dtype=np.int32)
    result_count = np.zeros(1, dtype=np.int32)

    # bornes sûres : au pire une solution est désactivée une fois par branche,
    # et chaque désactivation décrémente n cases
    removed_log = np.empty(n_solutions * n, dtype=np.int32)
    removed_top_box = np.zeros(1, dtype=np.int32)

    dec_log = np.empty(n_solutions * n * n, dtype=np.int32)
    dec_top_box = np.zeros(1, dtype=np.int32)

    search_exact_cover(
        0,
        n,
        sol_cells,
        cell_solutions,
        cell_fill,
        alive,
        covered,
        active_count,
        chosen,
        results,
        result_count,
        max_results,
        removed_log,
        removed_top_box,
        dec_log,
        dec_top_box,
    )

    elapsed = time.time() - start
    print(f"\nPhase 2 Numba exact-cover terminée en {elapsed:.3f}s")
    print(f"Assemblages valides trouvés : {int(result_count[0])}")

    out: list[list[int]] = []
    for i in range(int(result_count[0])):
        out.append([int(results[i, j]) for j in range(n)])
    return out


# ============================================================
# Affichage
# ============================================================

def print_partition_as_coloring(
    partition: list[int],
    queen_solutions: list[list[int]],
    n: int,
) -> None:
    color_of_vertex = [-1] * (n * n)

    for color, sid in enumerate(partition):
        order = queen_solutions[sid]
        for r, c in enumerate(order):
            v = vertex_id(r, c, n)
            color_of_vertex[v] = color

    print("\nColoration (case -> couleur) :")
    for r in range(n):
        row = []
        for c in range(n):
            row.append(f"{color_of_vertex[vertex_id(r, c, n)]:2d}")
        print(" ".join(row))


# ============================================================
# Pipeline complet
# ============================================================

def main() -> None:
    n = int(input("Taille de l'échiquier : ").strip())

    print("\n=== Phase 1 : énumération complète des solutions N-Queens ===")
    t0 = time.time()
    queen_solutions = enumerate_n_queens_all(n)
    t1 = time.time()
    print(f"Énumération terminée : {len(queen_solutions)} solutions en {t1 - t0:.3f}s")

    print("\n=== Phase 2 : exact cover sparse spécialisé ===")
    partitions = find_n_coloration_from_precomputed_solutions_numba(
        queen_solutions,
        n,
        max_results=1,
    )

    print(f"\nNombre d'assemblages valides trouvés : {len(partitions)}")

    for i, partition in enumerate(partitions, start=1):
        print(f"\n===== Assemblage #{i} =====")
        for color, sid in enumerate(partition):
            print(f"Couleur {color} -> solution #{sid + 1}")
        print_partition_as_coloring(partition, queen_solutions, n)


if __name__ == "__main__":
    main()