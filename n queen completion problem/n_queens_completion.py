from __future__ import annotations

import numpy as np
from numba import njit

from gen import generate_prefilled_queen_graph


FLOAT_DTYPE = np.float32


# ============================================================
# Utilitaires
# ============================================================

@njit(cache=True, inline="always")
def row_of(v: int, size: int) -> int:
    return v // size


@njit(cache=True, inline="always")
def col_of(v: int, size: int) -> int:
    return v % size


@njit(cache=True, inline="always")
def is_safe_global(
    row: int,
    col: int,
    size: int,
    col_used: np.ndarray,
    diag1_used: np.ndarray,
    diag2_used: np.ndarray,
) -> bool:
    return (
        col_used[col] == 0
        and diag1_used[row - col + (size - 1)] == 0
        and diag2_used[row + col] == 0
    )


# ============================================================
# Prétraitement des reines préplacées
# ============================================================

def build_prefilled_state(size: int, prefilled_queens: list[list[int]]):
    row_used = np.zeros(size, dtype=np.uint8)
    col_used = np.zeros(size, dtype=np.uint8)
    diag1_used = np.zeros(2 * size - 1, dtype=np.uint8)
    diag2_used = np.zeros(2 * size - 1, dtype=np.uint8)

    fixed_row_to_col = np.full(size, -1, dtype=np.int32)

    for q in prefilled_queens:
        r = int(q[0])
        c = int(q[1])

        if r < 0 or r >= size or c < 0 or c >= size:
            return False, row_used, col_used, diag1_used, diag2_used, fixed_row_to_col

        d1 = r - c + (size - 1)
        d2 = r + c

        if row_used[r] or col_used[c] or diag1_used[d1] or diag2_used[d2]:
            return False, row_used, col_used, diag1_used, diag2_used, fixed_row_to_col

        row_used[r] = 1
        col_used[c] = 1
        diag1_used[d1] = 1
        diag2_used[d2] = 1
        fixed_row_to_col[r] = c

    return True, row_used, col_used, diag1_used, diag2_used, fixed_row_to_col


def extract_open_lines(size: int, row_used: np.ndarray, col_used: np.ndarray):
    open_rows = np.where(row_used == 0)[0].astype(np.int32)
    open_cols = np.where(col_used == 0)[0].astype(np.int32)
    return open_rows, open_cols


# ============================================================
# Construction compacte des candidats
# ============================================================

def build_compact_problem(
    size: int,
    open_rows: np.ndarray,
    open_cols: np.ndarray,
    col_used: np.ndarray,
    diag1_used: np.ndarray,
    diag2_used: np.ndarray,
):
    candidates = []
    row_ranges = np.zeros((len(open_rows), 2), dtype=np.int32)

    start = 0
    for i, r in enumerate(open_rows):
        for c in open_cols:
            if is_safe_global.py_func(int(r), int(c), size, col_used, diag1_used, diag2_used):
                candidates.append((int(r), int(c)))
        end = len(candidates)
        row_ranges[i, 0] = start
        row_ranges[i, 1] = end
        start = end

    m = len(candidates)
    cand_rows = np.empty(m, dtype=np.int32)
    cand_cols = np.empty(m, dtype=np.int32)

    for i, (r, c) in enumerate(candidates):
        cand_rows[i] = r
        cand_cols[i] = c

    return cand_rows, cand_cols, row_ranges


def build_conflict_graph(cand_rows: np.ndarray, cand_cols: np.ndarray):
    m = len(cand_rows)

    degrees = np.zeros(m, dtype=np.int32)
    for i in range(m):
        ri = cand_rows[i]
        ci = cand_cols[i]
        for j in range(m):
            if i == j:
                continue
            rj = cand_rows[j]
            cj = cand_cols[j]
            if (
                ri == rj
                or ci == cj
                or (ri - ci) == (rj - cj)
                or (ri + ci) == (rj + cj)
            ):
                degrees[i] += 1

    max_degree = int(degrees.max()) if m > 0 else 0
    neighbors = np.full((m, max_degree), -1, dtype=np.int32)

    for i in range(m):
        ri = cand_rows[i]
        ci = cand_cols[i]
        k = 0
        for j in range(m):
            if i == j:
                continue
            rj = cand_rows[j]
            cj = cand_cols[j]
            if (
                ri == rj
                or ci == cj
                or (ri - ci) == (rj - cj)
                or (ri + ci) == (rj + cj)
            ):
                neighbors[i, k] = j
                k += 1

    return neighbors, degrees


# ============================================================
# Jacobi sur graphe compact
# ============================================================

@njit(cache=True)
def jacobi_solve_implicit(
    neighbors: np.ndarray,
    degrees: np.ndarray,
    fixed_vertices: np.ndarray,
    b: np.ndarray,
    max_iter: int,
    tol: float,
    x: np.ndarray,
    x_new: np.ndarray,
) -> None:
    n = len(degrees)

    for i in range(n):
        x[i] = 0.0
        x_new[i] = 0.0

    for _ in range(max_iter):
        max_diff = 0.0

        for i in range(n):
            if fixed_vertices[i] != 0:
                new_val = b[i]
            else:
                degi = float(degrees[i])
                s = 0.0
                deg = degrees[i]
                for k in range(deg):
                    j = neighbors[i, k]
                    if j >= 0:
                        s += x[j]
                if degi != 0.0:
                    new_val = (b[i] - s) / degi
                else:
                    new_val = x[i]

            x_new[i] = new_val
            diff = abs(new_val - x[i])
            if diff > max_diff:
                max_diff = diff

        tmp = x
        x = x_new
        x_new = tmp

        if max_diff < tol:
            break

    for i in range(n):
        x_new[i] = x[i]


@njit(cache=True)
def solve_all_sorties_implicit(
    neighbors: np.ndarray,
    degrees: np.ndarray,
    fixed_vertices: np.ndarray,
    sortie: np.ndarray,
    max_iter: int,
    tol: float,
    solutions: np.ndarray,
    work_x: np.ndarray,
    work_x_new: np.ndarray,
) -> None:
    nb_sorties, n = sortie.shape
    for i in range(nb_sorties):
        jacobi_solve_implicit(
            neighbors,
            degrees,
            fixed_vertices,
            sortie[i, :],
            max_iter,
            tol,
            work_x,
            work_x_new,
        )
        for j in range(n):
            solutions[i, j] = work_x_new[j]


# ============================================================
# Outils de recherche
# ============================================================

@njit(cache=True)
def any_row_without_candidate(
    cand_rows: np.ndarray,
    active: np.ndarray,
    open_rows: np.ndarray,
) -> bool:
    for i in range(len(open_rows)):
        row = open_rows[i]
        found = False
        for j in range(len(cand_rows)):
            if active[j] != 0 and cand_rows[j] == row:
                found = True
                break
        if not found:
            return True
    return False


@njit(cache=True)
def choose_next_row_mrv(
    cand_rows: np.ndarray,
    active: np.ndarray,
    open_rows: np.ndarray,
) -> int:
    best_row = -1
    best_count = 10**9

    for i in range(len(open_rows)):
        row = open_rows[i]
        cnt = 0
        for j in range(len(cand_rows)):
            if active[j] != 0 and cand_rows[j] == row:
                cnt += 1
        if cnt > 0 and cnt < best_count:
            best_count = cnt
            best_row = row

    return best_row


@njit(cache=True)
def rank_candidates_for_row_jacobi(
    target_row: int,
    cand_rows: np.ndarray,
    active: np.ndarray,
    solutions: np.ndarray,
) -> np.ndarray:
    n = len(cand_rows)
    idxs = np.empty(n, dtype=np.int32)
    scores = np.empty(n, dtype=np.float32)
    count = 0

    for i in range(n):
        if active[i] != 0 and cand_rows[i] == target_row:
            idxs[count] = i
            scores[count] = solutions[0, i]
            count += 1

    for i in range(count):
        best = i
        for j in range(i + 1, count):
            if scores[j] > scores[best]:
                best = j
        if best != i:
            tmpi = idxs[i]
            idxs[i] = idxs[best]
            idxs[best] = tmpi

            tmps = scores[i]
            scores[i] = scores[best]
            scores[best] = tmps

    return idxs[:count]


@njit(cache=True)
def apply_choice_compact(
    chosen: int,
    neighbors: np.ndarray,
    degrees: np.ndarray,
    active: np.ndarray,
    fixed_vertices: np.ndarray,
    touched_active: np.ndarray,
    touched_fixed: np.ndarray,
    touched_active_count: np.ndarray,
    touched_fixed_count: np.ndarray,
) -> None:
    ca = 0
    cf = 0

    if active[chosen] != 0:
        touched_active[ca] = chosen
        ca += 1
        active[chosen] = 0

    if fixed_vertices[chosen] == 0:
        touched_fixed[cf] = chosen
        cf += 1
        fixed_vertices[chosen] = 1

    deg = degrees[chosen]
    for k in range(deg):
        nb = neighbors[chosen, k]
        if nb >= 0 and active[nb] != 0:
            touched_active[ca] = nb
            ca += 1
            active[nb] = 0

    touched_active_count[0] = ca
    touched_fixed_count[0] = cf


@njit(cache=True)
def undo_choice_compact(
    active: np.ndarray,
    fixed_vertices: np.ndarray,
    touched_active: np.ndarray,
    touched_fixed: np.ndarray,
    touched_active_count: np.ndarray,
    touched_fixed_count: np.ndarray,
) -> None:
    for i in range(touched_active_count[0] - 1, -1, -1):
        active[touched_active[i]] = 1

    for i in range(touched_fixed_count[0] - 1, -1, -1):
        fixed_vertices[touched_fixed[i]] = 0


@njit(cache=True)
def mark_row_done(row_done_rows: np.ndarray, row_value: int) -> int:
    for i in range(len(row_done_rows)):
        if row_done_rows[i] == -1:
            row_done_rows[i] = row_value
            return i
    return -1


@njit(cache=True)
def unmark_row_done(row_done_rows: np.ndarray, idx: int) -> None:
    row_done_rows[idx] = -1


@njit(cache=True)
def row_already_done(row_done_rows: np.ndarray, row_value: int) -> bool:
    for i in range(len(row_done_rows)):
        if row_done_rows[i] == row_value:
            return True
    return False


@njit(cache=True)
def filter_active_rows(
    cand_rows: np.ndarray,
    active: np.ndarray,
    row_done_rows: np.ndarray,
    open_rows: np.ndarray,
    out_rows: np.ndarray,
) -> int:
    count = 0
    for i in range(len(open_rows)):
        row = open_rows[i]
        if row_already_done(row_done_rows, row):
            continue
        found = False
        for j in range(len(cand_rows)):
            if active[j] != 0 and cand_rows[j] == row:
                found = True
                break
        if found:
            out_rows[count] = row
            count += 1
    return count


@njit(cache=True)
def search_with_jacobi(
    cand_rows: np.ndarray,
    cand_cols: np.ndarray,
    neighbors: np.ndarray,
    degrees: np.ndarray,
    active: np.ndarray,
    fixed_vertices: np.ndarray,
    sortie: np.ndarray,
    chosen_for_row: np.ndarray,
    open_rows: np.ndarray,
    row_done_rows: np.ndarray,
    depth: int,
    solutions: np.ndarray,
    work_x: np.ndarray,
    work_x_new: np.ndarray,
    max_iter: int,
    tol: float,
) -> bool:
    if depth == len(open_rows):
        return True

    tmp_rows = np.empty(len(open_rows), dtype=np.int32)
    nb_rows_left = filter_active_rows(cand_rows, active, row_done_rows, open_rows, tmp_rows)
    if nb_rows_left == 0:
        return depth == len(open_rows)

    if any_row_without_candidate(cand_rows, active, tmp_rows[:nb_rows_left]):
        return False

    solve_all_sorties_implicit(
        neighbors,
        degrees,
        fixed_vertices,
        sortie,
        max_iter,
        tol,
        solutions,
        work_x,
        work_x_new,
    )

    target_row = choose_next_row_mrv(cand_rows, active, tmp_rows[:nb_rows_left])
    if target_row < 0:
        return False

    ranked = rank_candidates_for_row_jacobi(target_row, cand_rows, active, solutions)
    if len(ranked) == 0:
        return False

    touched_active = np.empty(len(cand_rows), dtype=np.int32)
    touched_fixed = np.empty(1, dtype=np.int32)
    touched_active_count = np.zeros(1, dtype=np.int32)
    touched_fixed_count = np.zeros(1, dtype=np.int32)

    for t in range(len(ranked)):
        chosen = ranked[t]
        row = cand_rows[chosen]
        col = cand_cols[chosen]

        row_slot = mark_row_done(row_done_rows, row)
        if row_slot < 0:
            return False

        chosen_for_row[row] = col

        touched_sortie_pos = np.empty(len(cand_rows), dtype=np.int32)
        touched_sortie_old = np.empty(len(cand_rows), dtype=np.float32)
        touched_sortie_count = 0

        for i in range(sortie.shape[0]):
            old = sortie[i, chosen]
            new = np.float32(1.0 if i == 0 else 0.0)
            if old != new:
                touched_sortie_pos[touched_sortie_count] = chosen
                touched_sortie_old[touched_sortie_count] = old
                touched_sortie_count += 1
                sortie[i, chosen] = new

        apply_choice_compact(
            chosen,
            neighbors,
            degrees,
            active,
            fixed_vertices,
            touched_active,
            touched_fixed,
            touched_active_count,
            touched_fixed_count,
        )

        if search_with_jacobi(
            cand_rows,
            cand_cols,
            neighbors,
            degrees,
            active,
            fixed_vertices,
            sortie,
            chosen_for_row,
            open_rows,
            row_done_rows,
            depth + 1,
            solutions,
            work_x,
            work_x_new,
            max_iter,
            tol,
        ):
            return True

        undo_choice_compact(
            active,
            fixed_vertices,
            touched_active,
            touched_fixed,
            touched_active_count,
            touched_fixed_count,
        )

        for z in range(touched_sortie_count - 1, -1, -1):
            sortie[0, touched_sortie_pos[z]] = touched_sortie_old[z]

        chosen_for_row[row] = -1
        unmark_row_done(row_done_rows, row_slot)

    return False


# ============================================================
# Solveur principal
# ============================================================

def solve_n_queens_with_prefill_jacobi(size: int, prefilled_queens: list[list[int]]):
    ok, row_used, col_used, diag1_used, diag2_used, fixed_row_to_col = build_prefilled_state(
        size, prefilled_queens
    )
    if not ok:
        return False, fixed_row_to_col, np.zeros((size, size), dtype=np.uint8)

    open_rows, open_cols = extract_open_lines(size, row_used, col_used)

    if len(open_rows) != len(open_cols):
        return False, fixed_row_to_col, np.zeros((size, size), dtype=np.uint8)

    cand_rows, cand_cols, row_ranges = build_compact_problem(
        size, open_rows, open_cols, col_used, diag1_used, diag2_used
    )

    if len(cand_rows) == 0:
        board = np.zeros((size, size), dtype=np.uint8)
        for r in range(size):
            c = fixed_row_to_col[r]
            if c >= 0:
                board[r, c] = 1
        return True, fixed_row_to_col.copy(), board

    neighbors, degrees = build_conflict_graph(cand_rows, cand_cols)

    n = len(cand_rows)
    sortie = np.zeros((1, n), dtype=FLOAT_DTYPE)
    sortie[0, :] = degrees.astype(FLOAT_DTYPE)

    fixed_vertices = np.zeros(n, dtype=np.uint8)
    active = np.ones(n, dtype=np.uint8)

    chosen_for_row = fixed_row_to_col.copy()
    row_done_rows = np.full(len(open_rows), -1, dtype=np.int32)

    solutions = np.empty((1, n), dtype=FLOAT_DTYPE)
    work_x = np.zeros(n, dtype=FLOAT_DTYPE)
    work_x_new = np.zeros(n, dtype=FLOAT_DTYPE)

    found = search_with_jacobi(
        cand_rows,
        cand_cols,
        neighbors,
        degrees,
        active,
        fixed_vertices,
        sortie,
        chosen_for_row,
        open_rows,
        row_done_rows,
        0,
        solutions,
        work_x,
        work_x_new,
        16,
        1e-5,
    )

    if not found:
        return False, chosen_for_row, np.zeros((size, size), dtype=np.uint8)

    board = np.zeros((size, size), dtype=np.uint8)
    for r in range(size):
        c = chosen_for_row[r]
        if c >= 0:
            board[r, c] = 1

    order = np.full(size, -1, dtype=np.int32)
    for r in range(size):
        c = chosen_for_row[r]
        if c >= 0:
            order[r] = r * size + c

    return True, order, board


# ============================================================
# Affichage
# ============================================================

def print_solution(order: np.ndarray, size: int) -> None:
    print("Solution trouvée")
    print("Premières positions (row, col) :")
    preview = min(size, 40)
    shown = 0
    for i in range(size):
        v = order[i]
        if v >= 0:
            print((row_of(v, size), col_of(v, size)))
            shown += 1
            if shown >= preview:
                break
    if size > preview:
        print(f"... aperçu limité à {preview} positions")


def print_board_excerpt(board: np.ndarray, limit: int = 30) -> None:
    size = board.shape[0]
    if size > limit:
        print(f"Échiquier {size}x{size}, affichage ASCII complet ignoré.")
        return

    for r in range(size):
        print(" ".join("Q" if board[r, c] else "." for c in range(size)))


# ============================================================
# Main
# ============================================================

def main() -> None:
    source_n = int(input("Taille source de l'instance Excluded Diagonals : "))
    num_diags = int(input("Nombre de diagonales exclues à utiliser : "))
    min_in_file = int(input("min_in_file : "))
    seed = int(input("seed : "))

    instance = generate_prefilled_queen_graph(
        n=source_n,
        num_diags=num_diags,
        min_in_file=min_in_file,
        seed=seed,
    )

    board_size = int(instance["board_size"])
    prefilled_queens = instance["prefilled_queens"]

    print("\nInstance générée")
    print("source_n =", instance["source_n"])
    print("num_diags_used =", instance["num_diags_used"])
    print("board_size =", board_size)
    print("queens_left_to_place =", instance["queens_left_to_place"])
    print("prefilled queens =", len(prefilled_queens))

    found, order, board = solve_n_queens_with_prefill_jacobi(board_size, prefilled_queens)

    if not found:
        print("\nAucune solution trouvée pour cette instance préremplie.")
        return

    print()
    print_solution(order, board_size)
    print()
    print_board_excerpt(board)


if __name__ == "__main__":
    main()