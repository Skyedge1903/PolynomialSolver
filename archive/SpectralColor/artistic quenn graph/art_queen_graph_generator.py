from __future__ import annotations

import math
import os
from pathlib import Path

from numba import njit
import numpy as np
import pygame
import pygame.gfxdraw


# ============================================================
# Solveur
# ============================================================

FLOAT_DTYPE = np.float32


@njit(cache=True, inline="always")
def vertex_id(row: int, col: int, size: int) -> int:
    return row * size + col


@njit(cache=True, inline="always")
def row_of(v: int, size: int) -> int:
    return v // size


@njit(cache=True, inline="always")
def col_of(v: int, size: int) -> int:
    return v % size


@njit(cache=True)
def generate_queen_graph_dense(size: int) -> tuple[np.ndarray, np.ndarray]:
    n = size * size

    row_counts = np.zeros(size, dtype=np.int32)
    col_counts = np.zeros(size, dtype=np.int32)
    diag1_counts = np.zeros(2 * size - 1, dtype=np.int32)
    diag2_counts = np.zeros(2 * size - 1, dtype=np.int32)

    for r in range(size):
        row_counts[r] = size
        col_counts[r] = size

    for d in range(2 * size - 1):
        x = d - (size - 1)
        diag1_counts[d] = size - abs(x)
        diag2_counts[d] = d + 1 if d < size else 2 * size - 1 - d

    degrees = np.empty(n, dtype=np.int16)
    max_degree = 0

    for r in range(size):
        for c in range(size):
            v = vertex_id(r, c, size)
            d1 = r - c + (size - 1)
            d2 = r + c
            deg = (
                (row_counts[r] - 1)
                + (col_counts[c] - 1)
                + (diag1_counts[d1] - 1)
                + (diag2_counts[d2] - 1)
            )
            degrees[v] = deg
            if deg > max_degree:
                max_degree = deg

    neighbors = np.full((n, max_degree), -1, dtype=np.int32)

    for r in range(size):
        for c in range(size):
            v = vertex_id(r, c, size)
            k = 0

            for cc in range(size):
                if cc != c:
                    neighbors[v, k] = vertex_id(r, cc, size)
                    k += 1

            for rr in range(size):
                if rr != r:
                    neighbors[v, k] = vertex_id(rr, c, size)
                    k += 1

            rr = r - min(r, c)
            cc = c - min(r, c)
            while rr < size and cc < size:
                if rr != r:
                    neighbors[v, k] = vertex_id(rr, cc, size)
                    k += 1
                rr += 1
                cc += 1

            s = r + c
            rr = 0 if s < size else s - (size - 1)
            cc = s if s < size else size - 1
            while rr < size and cc >= 0:
                if rr != r:
                    neighbors[v, k] = vertex_id(rr, cc, size)
                    k += 1
                rr += 1
                cc -= 1

    return np.ascontiguousarray(neighbors), np.ascontiguousarray(degrees)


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


@njit(cache=True, inline="always")
def is_safe_position(
    row: int,
    col: int,
    size: int,
    col_used: np.ndarray,
    diag1_used: np.ndarray,
    diag2_used: np.ndarray,
) -> bool:
    d1 = row - col + (size - 1)
    d2 = row + col
    return col_used[col] == 0 and diag1_used[d1] == 0 and diag2_used[d2] == 0


@njit(cache=True)
def future_rows_feasible(
    start_row: int,
    size: int,
    col_used: np.ndarray,
    diag1_used: np.ndarray,
    diag2_used: np.ndarray,
) -> bool:
    for row in range(start_row, size):
        found = False
        for col in range(size):
            if is_safe_position(row, col, size, col_used, diag1_used, diag2_used):
                found = True
                break
        if not found:
            return False
    return True


@njit(cache=True)
def rank_candidates_for_row(
    solutions: np.ndarray,
    row: int,
    size: int,
    col_used: np.ndarray,
    diag1_used: np.ndarray,
    diag2_used: np.ndarray,
) -> np.ndarray:
    nb_sorties, n = solutions.shape

    packed = np.full(size, -1, dtype=np.int32)
    scores = np.full(size, np.float32(-1e30), dtype=np.float32)
    order = np.full(size, -1, dtype=np.int32)
    count = 0

    for col in range(size):
        if not is_safe_position(row, col, size, col_used, diag1_used, diag2_used):
            continue

        v = vertex_id(row, col, size)

        best_sortie = 0
        best_score = solutions[0, v]
        for s in range(1, nb_sorties):
            if solutions[s, v] > best_score:
                best_score = solutions[s, v]
                best_sortie = s

        packed[count] = best_sortie * n + v
        scores[count] = best_score
        order[count] = count
        count += 1

    for i in range(count):
        best = i
        for j in range(i + 1, count):
            if scores[j] > scores[best] or (scores[j] == scores[best] and order[j] < order[best]):
                best = j

        if best != i:
            tmp_score = scores[i]
            scores[i] = scores[best]
            scores[best] = tmp_score

            tmp_packed = packed[i]
            packed[i] = packed[best]
            packed[best] = tmp_packed

            tmp_order = order[i]
            order[i] = order[best]
            order[best] = tmp_order

    return packed[:count]


@njit(cache=True)
def apply_choice_inplace(
    sortie: np.ndarray,
    fixed_vertices: np.ndarray,
    touched_sortie_pos: np.ndarray,
    touched_sortie_old: np.ndarray,
    touched_vertex_pos: np.ndarray,
    touched_count_sortie: np.ndarray,
    touched_count_vertex: np.ndarray,
    index_max: int,
    j: int,
    neighbors: np.ndarray,
    degrees: np.ndarray,
) -> None:
    nb_sorties, _ = sortie.shape

    cs = 0
    cv = 0

    for i in range(nb_sorties):
        old = sortie[i, j]
        new = np.float32(1.0 if i == index_max else 0.0)
        if old != new:
            touched_sortie_pos[cs, 0] = i
            touched_sortie_pos[cs, 1] = j
            touched_sortie_old[cs] = old
            cs += 1
            sortie[i, j] = new

    deg = degrees[j]
    for k in range(deg):
        voisin = neighbors[j, k]
        old = sortie[index_max, voisin]
        if old != 0.0:
            touched_sortie_pos[cs, 0] = index_max
            touched_sortie_pos[cs, 1] = voisin
            touched_sortie_old[cs] = old
            cs += 1
            sortie[index_max, voisin] = np.float32(0.0)

    if fixed_vertices[j] == 0:
        touched_vertex_pos[cv] = j
        cv += 1
        fixed_vertices[j] = 1

    touched_count_sortie[0] = cs
    touched_count_vertex[0] = cv


@njit(cache=True)
def undo_choice_inplace(
    sortie: np.ndarray,
    fixed_vertices: np.ndarray,
    touched_sortie_pos: np.ndarray,
    touched_sortie_old: np.ndarray,
    touched_vertex_pos: np.ndarray,
    touched_count_sortie: np.ndarray,
    touched_count_vertex: np.ndarray,
) -> None:
    for idx in range(touched_count_sortie[0] - 1, -1, -1):
        i = touched_sortie_pos[idx, 0]
        j = touched_sortie_pos[idx, 1]
        sortie[i, j] = touched_sortie_old[idx]

    for idx in range(touched_count_vertex[0] - 1, -1, -1):
        j = touched_vertex_pos[idx]
        fixed_vertices[j] = 0


@njit(cache=True)
def choose_best_candidate_backtracking(
    neighbors: np.ndarray,
    degrees: np.ndarray,
    fixed_vertices: np.ndarray,
    sortie: np.ndarray,
    order: np.ndarray,
    used: np.ndarray,
    col_used: np.ndarray,
    diag1_used: np.ndarray,
    diag2_used: np.ndarray,
    depth: int,
    size: int,
    max_iter: int,
    tol: float,
    solutions: np.ndarray,
    work_x: np.ndarray,
    work_x_new: np.ndarray,
) -> bool:
    if depth == size:
        return True

    row = depth
    n = size * size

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

    candidates = rank_candidates_for_row(
        solutions, row, size, col_used, diag1_used, diag2_used
    )

    max_deg = 0
    for i in range(len(degrees)):
        if degrees[i] > max_deg:
            max_deg = degrees[i]

    max_touch_sortie = n + max_deg
    touched_sortie_pos = np.empty((max_touch_sortie, 2), dtype=np.int32)
    touched_sortie_old = np.empty(max_touch_sortie, dtype=sortie.dtype)
    touched_vertex_pos = np.empty(1, dtype=np.int32)
    touched_count_sortie = np.zeros(1, dtype=np.int32)
    touched_count_vertex = np.zeros(1, dtype=np.int32)

    for idx in range(len(candidates)):
        data = candidates[idx]
        index_max = data // n
        v = data % n
        col = col_of(v, size)
        d1 = row - col + (size - 1)
        d2 = row + col

        used[v] = 1
        col_used[col] = 1
        diag1_used[d1] = 1
        diag2_used[d2] = 1
        order[depth] = v

        apply_choice_inplace(
            sortie,
            fixed_vertices,
            touched_sortie_pos,
            touched_sortie_old,
            touched_vertex_pos,
            touched_count_sortie,
            touched_count_vertex,
            index_max,
            v,
            neighbors,
            degrees,
        )

        if future_rows_feasible(depth + 1, size, col_used, diag1_used, diag2_used):
            if choose_best_candidate_backtracking(
                neighbors,
                degrees,
                fixed_vertices,
                sortie,
                order,
                used,
                col_used,
                diag1_used,
                diag2_used,
                depth + 1,
                size,
                max_iter,
                tol,
                solutions,
                work_x,
                work_x_new,
            ):
                return True

        undo_choice_inplace(
            sortie,
            fixed_vertices,
            touched_sortie_pos,
            touched_sortie_old,
            touched_vertex_pos,
            touched_count_sortie,
            touched_count_vertex,
        )

        used[v] = 0
        col_used[col] = 0
        diag1_used[d1] = 0
        diag2_used[d2] = 0
        order[depth] = -1

    return False


@njit(cache=True)
def order_to_board(order: np.ndarray, size: int) -> np.ndarray:
    board = np.zeros((size, size), dtype=np.uint8)
    for i in range(size):
        v = order[i]
        if v >= 0:
            board[row_of(v, size), col_of(v, size)] = 1
    return board


def solve_n_queens(size: int) -> tuple[bool, np.ndarray, np.ndarray]:
    neighbors, degrees = generate_queen_graph_dense(size)

    n = len(degrees)
    sortie = np.zeros((1, n), dtype=FLOAT_DTYPE)
    sortie[0, :] = degrees.astype(FLOAT_DTYPE)

    fixed_vertices = np.zeros(n, dtype=np.uint8)

    order = np.full(size, -1, dtype=np.int32)
    used = np.zeros(n, dtype=np.uint8)
    col_used = np.zeros(size, dtype=np.uint8)
    diag1_used = np.zeros(2 * size - 1, dtype=np.uint8)
    diag2_used = np.zeros(2 * size - 1, dtype=np.uint8)

    solutions = np.empty((1, n), dtype=FLOAT_DTYPE)
    work_x = np.zeros(n, dtype=FLOAT_DTYPE)
    work_x_new = np.zeros(n, dtype=FLOAT_DTYPE)

    found = choose_best_candidate_backtracking(
        neighbors,
        degrees,
        fixed_vertices,
        sortie,
        order,
        used,
        col_used,
        diag1_used,
        diag2_used,
        0,
        size,
        8,
        1e-5,
        solutions,
        work_x,
        work_x_new,
    )

    if not found:
        return False, order, np.zeros((size, size), dtype=np.uint8)

    return True, order, order_to_board(order, size)


# ============================================================
# Rendu
# ============================================================

LIGHT_SQUARE = (247, 243, 252)
DARK_SQUARE = (235, 228, 245)
BG_TOP = (240, 235, 248)
BG_BOTTOM = (223, 214, 239)
FRAME_OUTER = (188, 176, 209)
FRAME_INNER = (210, 200, 227)
GRID_COLOR = (170, 160, 194)

# Palette pensée pour rester bien visible sur échiquier clair + fond violet doux
QUEEN_PALETTE = [
    (166, 45, 101),
    (56, 82, 176),
    (32, 130, 136),
    (133, 76, 179),
    (188, 90, 54),
    (34, 120, 82),
    (204, 78, 140),
    (112, 92, 186),
]


def ensure_hidden_display() -> None:
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((1, 1), pygame.HIDDEN)


def find_queen_png() -> Path:
    candidates = [
        Path("dame.png"),
        Path(__file__).resolve().parent / "dame.png",
    ]
    for path in candidates:
        if path.exists() and path.is_file():
            return path.resolve()

    raise FileNotFoundError(
        "Impossible de trouver 'dame.png'. Place le fichier dans le même dossier que ce script."
    )


def load_and_scale_queen_png(cell_size: int) -> pygame.Surface:
    ensure_hidden_display()
    queen_path = find_queen_png()
    original = pygame.image.load(str(queen_path)).convert_alpha()

    target_h = max(1, int(cell_size * 0.84))
    ratio = target_h / max(1, original.get_height())
    target_w = max(1, int(original.get_width() * ratio))

    return pygame.transform.smoothscale(original, (target_w, target_h))


def tint_surface(surface: pygame.Surface, color: tuple[int, int, int]) -> pygame.Surface:
    tinted = surface.copy()
    tinted.fill((0, 0, 0, 255), None, pygame.BLEND_RGBA_MULT)
    tinted.fill(color + (0,), None, pygame.BLEND_RGBA_ADD)
    return tinted


def draw_vertical_gradient(surface: pygame.Surface, top_color, bottom_color) -> None:
    width, height = surface.get_size()
    for y in range(height):
        t = y / max(1, height - 1)
        color = (
            int(top_color[0] * (1 - t) + bottom_color[0] * t),
            int(top_color[1] * (1 - t) + bottom_color[1] * t),
            int(top_color[2] * (1 - t) + bottom_color[2] * t),
        )
        pygame.draw.line(surface, color, (0, y), (width, y))


def compute_render_geometry(size: int) -> tuple[int, int, int, int]:
    if size <= 12:
        image_px = 4200
        margin = 180
    elif size <= 32:
        image_px = 4800
        margin = 150
    elif size <= 96:
        image_px = 5600
        margin = 110
    elif size <= 256:
        image_px = 6400
        margin = 70
    else:
        image_px = 7200
        margin = 36

    board_px = image_px - 2 * margin
    cell = max(1, board_px // size)
    board_px = cell * size
    final_px = board_px + 2 * margin
    return final_px, final_px, margin, cell


def draw_background(surface: pygame.Surface) -> None:
    draw_vertical_gradient(surface, BG_TOP, BG_BOTTOM)


def draw_board_base(
    surface: pygame.Surface,
    margin: int,
    size: int,
    cell: int,
) -> pygame.Rect:
    board_px = size * cell
    frame_rect = pygame.Rect(margin, margin, board_px, board_px)

    shadow = pygame.Surface((board_px + 52, board_px + 52), pygame.SRCALPHA)
    pygame.draw.rect(
        shadow,
        (112, 96, 144, 42),
        shadow.get_rect(),
        border_radius=max(14, cell // 2),
    )
    surface.blit(shadow, (margin - 26, margin - 14))

    border_outer = max(4, min(24, cell // 3 if cell > 4 else 4))
    border_inner = max(2, min(14, cell // 5 if cell > 6 else 2))

    pygame.draw.rect(
        surface,
        FRAME_OUTER,
        frame_rect.inflate(border_outer * 2, border_outer * 2),
        border_radius=max(8, min(24, cell // 2)),
    )
    pygame.draw.rect(
        surface,
        FRAME_INNER,
        frame_rect.inflate(border_inner * 2, border_inner * 2),
        border_radius=max(6, min(18, cell // 3)),
    )

    board = pygame.Surface((board_px, board_px), pygame.SRCALPHA)

    if cell == 1:
        arr = pygame.surfarray.pixels3d(board)
        for r in range(size):
            for c in range(size):
                arr[c, r] = LIGHT_SQUARE if (r + c) % 2 == 0 else DARK_SQUARE
        del arr
    else:
        for r in range(size):
            y = r * cell
            for c in range(size):
                x = c * cell
                color = LIGHT_SQUARE if (r + c) % 2 == 0 else DARK_SQUARE
                pygame.draw.rect(board, color, (x, y, cell, cell))

    surface.blit(board, frame_rect.topleft)

    if cell >= 6 and size <= 220:
        grid_layer = pygame.Surface((board_px, board_px), pygame.SRCALPHA)
        line_w = max(1, min(2, cell // 10))
        for i in range(size + 1):
            x = i * cell
            y = i * cell
            pygame.draw.line(grid_layer, (*GRID_COLOR, 72), (x, 0), (x, board_px), line_w)
            pygame.draw.line(grid_layer, (*GRID_COLOR, 72), (0, y), (board_px, y), line_w)
        surface.blit(grid_layer, frame_rect.topleft)

    return frame_rect


def queen_color(index: int) -> tuple[int, int, int]:
    return QUEEN_PALETTE[index % len(QUEEN_PALETTE)]


def cell_center(margin: int, cell: int, row: int, col: int) -> tuple[int, int]:
    return (
        margin + col * cell + cell // 2,
        margin + row * cell + cell // 2,
    )


def board_bounds_for_queen(
    margin: int, cell: int, size: int, row: int, col: int
) -> tuple[
    tuple[int, int], tuple[int, int],
    tuple[int, int], tuple[int, int],
    tuple[int, int], tuple[int, int],
    tuple[int, int], tuple[int, int]
]:
    x0 = margin
    y0 = margin
    board_px = size * cell

    cx, cy = cell_center(margin, cell, row, col)

    row_start = (x0, cy)
    row_end = (x0 + board_px, cy)

    col_start = (cx, y0)
    col_end = (cx, y0 + board_px)

    d = row - col
    r_start = max(0, d)
    c_start = max(0, -d)
    r_end = min(size - 1, size - 1 + d)
    c_end = min(size - 1, size - 1 - d)
    diag1_start = cell_center(margin, cell, r_start, c_start)
    diag1_end = cell_center(margin, cell, r_end, c_end)

    s = row + col
    r_start2 = max(0, s - (size - 1))
    c_start2 = min(size - 1, s)
    r_end2 = min(size - 1, s)
    c_end2 = max(0, s - (size - 1))
    diag2_start = cell_center(margin, cell, r_start2, c_start2)
    diag2_end = cell_center(margin, cell, r_end2, c_end2)

    return (
        row_start, row_end,
        col_start, col_end,
        diag1_start, diag1_end,
        diag2_start, diag2_end,
    )


def draw_attack_line_inplace(
    layer: pygame.Surface,
    start: tuple[int, int],
    end: tuple[int, int],
    color: tuple[int, int, int],
    alpha_core: int,
    alpha_glow: int,
    width_core: int,
    width_glow: int,
) -> None:
    pygame.draw.line(layer, (*color, alpha_glow), start, end, width_glow)
    pygame.draw.aaline(layer, (*color, min(255, alpha_core)), start, end)
    if width_core > 1:
        pygame.draw.line(layer, (*color, alpha_core), start, end, width_core)


def extract_queens(board: np.ndarray, size: int) -> list[tuple[int, int]]:
    queens: list[tuple[int, int]] = []
    for r in range(size):
        for c in range(size):
            if board[r, c] == 1:
                queens.append((r, c))
    return queens


def draw_threats(
    surface: pygame.Surface,
    queens: list[tuple[int, int]],
    margin: int,
    cell: int,
    size: int,
) -> None:
    if not queens:
        return

    threat_layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)

    line_glow_w = max(2, int(cell * 0.28))
    line_core_w = max(1, int(cell * 0.08))

    for idx, (r, c) in enumerate(queens):
        color = queen_color(idx)
        (
            row_start, row_end,
            col_start, col_end,
            diag1_start, diag1_end,
            diag2_start, diag2_end,
        ) = board_bounds_for_queen(margin, cell, size, r, c)

        draw_attack_line_inplace(
            threat_layer, row_start, row_end, color,
            alpha_core=94, alpha_glow=24,
            width_core=line_core_w, width_glow=line_glow_w
        )
        draw_attack_line_inplace(
            threat_layer, col_start, col_end, color,
            alpha_core=94, alpha_glow=24,
            width_core=line_core_w, width_glow=line_glow_w
        )
        draw_attack_line_inplace(
            threat_layer, diag1_start, diag1_end, color,
            alpha_core=94, alpha_glow=24,
            width_core=line_core_w, width_glow=max(2, int(line_glow_w * 0.9))
        )
        draw_attack_line_inplace(
            threat_layer, diag2_start, diag2_end, color,
            alpha_core=94, alpha_glow=24,
            width_core=line_core_w, width_glow=max(2, int(line_glow_w * 0.9))
        )

    surface.blit(threat_layer, (0, 0))


def draw_queen_pieces(
    surface: pygame.Surface,
    queens: list[tuple[int, int]],
    margin: int,
    cell: int,
) -> None:
    if cell >= 2:
        base_queen_surface = load_and_scale_queen_png(cell)

        for idx, (r, c) in enumerate(queens):
            color = queen_color(idx)
            x = margin + c * cell
            y = margin + r * cell
            cx, cy = x + cell // 2, y + cell // 2

            queen_tinted = tint_surface(base_queen_surface, color)

            shadow = pygame.Surface(
                (queen_tinted.get_width() + 10, queen_tinted.get_height() + 10),
                pygame.SRCALPHA,
            )
            pygame.draw.ellipse(
                shadow,
                (92, 74, 122, 42),
                (4, shadow.get_height() - max(3, cell // 6), shadow.get_width() - 8, max(2, cell // 6)),
            )
            srect = shadow.get_rect(center=(cx + max(1, cell // 18), cy + max(2, cell // 10)))
            surface.blit(shadow, srect)

            qrect = queen_tinted.get_rect(center=(cx, cy))
            surface.blit(queen_tinted, qrect)
    else:
        for idx, (r, c) in enumerate(queens):
            color = queen_color(idx)
            px = margin + c * cell
            py = margin + r * cell
            surface.set_at((px, py), color)


def render_board_image(
    size: int,
    board: np.ndarray,
    output_path: str,
) -> pygame.Surface:
    pygame.init()
    pygame.font.init()
    ensure_hidden_display()

    width, height, margin, cell = compute_render_geometry(size)
    surface = pygame.Surface((width, height), pygame.SRCALPHA)

    queens = extract_queens(board, size)

    draw_background(surface)
    draw_board_base(surface, margin, size, cell)
    draw_threats(surface, queens, margin, cell, size)
    draw_queen_pieces(surface, queens, margin, cell)

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    pygame.image.save(surface, output_path)
    return surface


# ============================================================
# Affichage / CLI
# ============================================================

def print_solution(order: np.ndarray, size: int) -> None:
    print("Solution trouvée")
    print("Premières positions (row, col) :")
    preview = min(size, 20)
    for i in range(preview):
        v = order[i]
        print((row_of(v, size), col_of(v, size)))
    if size > preview:
        print(f"... {size - preview} positions supplémentaires non affichées")


def show_window(surface: pygame.Surface) -> None:
    screen = pygame.display.set_mode(surface.get_size())
    pygame.display.set_caption("N-Queens")
    clock = pygame.time.Clock()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.blit(surface, (0, 0))
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


def main() -> None:
    size = int(input("Taille de l'échiquier : "))

    found, order, board = solve_n_queens(size)

    if not found:
        print("Aucune solution")
        return

    print_solution(order, size)

    output_file = f"n_queens_art_{size}.png"
    surface = render_board_image(size=size, board=board, output_path=output_file)

    print(f"\nImage sauvegardée : {output_file}")
    print("Image dame utilisée :", find_queen_png())
    print("Ferme la fenêtre pour terminer.")

    show_window(surface)


if __name__ == "__main__":
    main()