import random

def An(n):
    assert n % 6 in (1, 5)
    return [[i, (2 * i) % n] for i in range(n)]

def Bn(n):
    assert n % 6 in (1, 5)
    return [[(2 * i) % n, i] for i in range(n)]

def timesn(n, q):
    return [q[0] * n, q[1] * n]

def plusqueen(q1, q2):
    return [q1[0] + q2[0], q1[1] + q2[1]]

def offsetqueens(n, offsetq, queens):
    return [plusqueen(timesn(n, offsetq), q) for q in queens]

q19col0 = [0, 8]
q19col19 = [19, 8]
q19row0 = [17, 0]
q19row19 = [17, 19]
q19rest = [
    [1, 12], [2, 17], [3, 7], [4, 10], [5, 15], [6, 1], [7, 16],
    [8, 13], [9, 2], [10, 6], [11, 18], [12, 3], [13, 5], [14, 11],
    [15, 9], [16, 14], [18, 4]
]

def checkrowcols(queens):
    rows = set()
    cols = set()
    for x, y in queens:
        if x in cols or y in rows:
            return False
        cols.add(x)
        rows.add(y)
    return True

def checkdiags(queens):
    d1 = set()
    d2 = set()
    for x, y in queens:
        a = x + y
        b = x - y
        if a in d1 or b in d2:
            return False
        d1.add(a)
        d2.add(b)
    return True

def checknoattack(queens):
    return checkrowcols(queens) and checkdiags(queens)

def reduce3to2(M3):
    n3, P3, m3, C3, R3 = M3
    assert len(C3) == len(R3)
    assert m3 == len(C3) + len(P3)

    if n3 % 3 == 2:
        nprime = n3 * 2 + 1
    else:
        nprime = n3 * 2 - 1

    an = An(nprime)
    bn = Bn(nprime)

    Cprime = C3 + [q[0] for q in P3]
    Rprime = R3 + [q[1] for q in P3]

    qscol0 = [q for q in offsetqueens(nprime, q19col0, an) if q[0] not in Cprime]
    qsrow0 = [q for q in offsetqueens(nprime, q19row0, bn) if q[1] not in Rprime]
    qsrest = qscol0 + qsrow0

    for qr in q19rest:
        qsrest += offsetqueens(nprime, qr, an)

    Cprime = sorted(Cprime)
    Rprime = sorted(Rprime)

    QC = [[i, 2 * Cprime[i]] for i in range(m3)]
    QR = [[2 * Rprime[i], i] for i in range(m3)]

    result = list(P3)
    result += offsetqueens(nprime, q19col19, QC)
    result += offsetqueens(nprime, q19row19, QR)
    result += qsrest

    assert checknoattack(result)
    return [19 * nprime + m3, result]

def reduce4to3(n4, m4, C4, R4, D4diff, D4sum):
    n3 = n4 * 7 - 3
    m3 = m4 + len(D4diff) + len(D4sum)
    Qdiff = [[6 * n4 - 3 - d, 3 * n4 - 1 - 2 * d] for d in D4diff]
    Qsum = [[2 * n4 - 2 - d, n4 + 2 * d] for d in D4sum]
    C3 = [c + 3 * n4 - 2 for c in C4]
    R3 = list(R4)
    return [n3, Qdiff + Qsum, m3, C3, R3]

def reducesimple4to3(n, Ddiff, Dsum):
    return reduce4to3(n, n, list(range(n)), list(range(n)), Ddiff, Dsum)

def reducesimple4to2(n, Ddiff, Dsum):
    return reduce3to2(reducesimple4to3(n, Ddiff, Dsum))

def noattack_partial(q, rows, cols, d1, d2, n):
    x, y = q
    return (
        rows[x] == 0 and
        cols[y] == 0 and
        d1[x + y] == 0 and
        d2[x - y + n - 1] == 0
    )

def generate_excluded_diagonals(n, min_in_file=4, seed=None):
    rng = random.Random(seed)

    rows = [0] * n
    cols = [0] * n
    numinrow = [n] * n
    numincol = [n] * n
    d1 = [0] * (2 * n - 1)
    d2 = [0] * (2 * n - 1)

    diags1 = list(range(2 * n - 1))
    diags2 = list(range(2 * n - 1))
    rng.shuffle(diags1)
    rng.shuffle(diags2)

    outdiags = []

    def updatediag(d, direction):
        killedrows = []
        killedcols = []
        for row in range(n):
            col = d - row if direction == 1 else row - d + n - 1
            if 0 <= col < n and noattack_partial([row, col], rows, cols, d1, d2, n):
                if numinrow[row] <= min_in_file or numincol[col] <= min_in_file:
                    return False
                killedrows.append(row)
                killedcols.append(col)

        for row in killedrows:
            numinrow[row] -= 1
        for col in killedcols:
            numincol[col] -= 1

        if direction == 1:
            d1[d] = 1
            outdiags.append([d, 1])
        else:
            d2[d] = 1
            outdiags.append([d, 0])
        return True

    while diags1 or diags2:
        if not diags1:
            direction = -1
            d = diags2.pop()
        elif not diags2:
            direction = 1
            d = diags1.pop()
        else:
            direction = rng.choice([-1, 1])
            d = diags1.pop() if direction == 1 else diags2.pop()

        updatediag(d, direction)

    return outdiags

def prefix_to_diff_sum(n, diag_prefix):
    Ddiff, Dsum = [], []
    for d, t in diag_prefix:
        if t == 1:
            Dsum.append(d)
        else:
            Ddiff.append(d - n + 1)
    return Ddiff, Dsum

def generate_prefilled_queen_graph(n, num_diags=None, min_in_file=4, seed=None):
    diags = generate_excluded_diagonals(n, min_in_file=min_in_file, seed=seed)
    if num_diags is None:
        num_diags = len(diags)
    if num_diags > len(diags):
        raise ValueError("num_diags > nombre de diagonales disponibles")

    prefix = diags[:num_diags]
    Ddiff, Dsum = prefix_to_diff_sum(n, prefix)
    final_n, init_queens = reducesimple4to2(n, Ddiff, Dsum)

    return {
        "source_n": n,
        "num_diags_used": num_diags,
        "excluded_diagonals": prefix,
        "board_size": final_n,
        "prefilled_queens": init_queens,
        "queens_left_to_place": n
    }


if __name__ == "__main__":
    instance = generate_prefilled_queen_graph(n=10, num_diags=10, min_in_file=4, seed=1)

    print(instance["board_size"])
    print(len(instance["prefilled_queens"]))
    print(instance["excluded_diagonals"][:5])
    print(instance["prefilled_queens"][:10])