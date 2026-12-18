"""
analyse/exp5_temoins.py
=======================
EXPERIENCE 5 -- LES DEUX TEMOINS a citer dans le rapport.

  TEMOIN D'INCOMPLETUDE GLOBALE
    une cellule que l'agent ne peut PAS entrer (croyance > 0) alors que
    l'enumeration EXHAUSTIVE prouve qu'elle est sure, et de surcroft
    AUCUN de ses voisins traites n'a percu "pas de brise" (z_i = 0).
    -> la certitude ne peut venir que d'un raisonnement GLOBAL sur les
       m fosses, que la regle locale de l'agent ne sait pas faire.

  TEMOIN DE FAUSSE PROBABILITE
    une cellule ou l'agent affiche la croyance MAXIMALE 1.0 alors que
    l'enumeration prouve qu'elle est sure.
    -> le champ [0] de ma_dimension n'est pas une probabilite : c'est un
       compteur normalise qui sature a 1.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld                        # noqa: E402
from analyse.noyau import (run_agent, ExactOracle,         # noqa: E402
                           neighbours_of)


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


def label_of(cell):
    return chr(cell[0] + ord('A')) + chr(cell[1] + ord('1'))


def compte(n, ww, md, lab, letter='B'):
    """k_i, z_i, u_i, d_i pour la cellule de libelle lab."""
    c = decode(lab)
    vois = neighbours_of(n, c)
    u = sum(1 for v in vois if label_of(v) in md)
    k = z = 0
    for v in vois:
        if label_of(v) in md:
            continue
        t = ww.observed.get(v)
        if t is None:
            continue
        if letter in t:
            k += 1
        else:
            z += 1
    return k, z, u, len(vois)


def show_board(n, ww):
    for j in range(n):
        ligne = []
        for i in range(n):
            c = (i, j)
            ligne.append(" S " if c == (0, 0) else
                         " X " if c in ww.pits else
                         " W " if c == ww.wumpus else " . ")
        print(f"          {j+1}" + "".join(ligne))


def percepts(ww):
    return ", ".join(f"{label_of(c)}={'B' if 'B' in t else '-'}"
                     for c, t in sorted(ww.observed.items()))


def cherche(n=4, n_mondes=200):
    w_glob = None
    w_prob = None

    for s in range(1, n_mondes + 1):
        if w_glob and w_prob:
            break
        random.seed(s)
        ww = WumpusWorld(n=n)
        orc = ExactOracle(n=n, m=len(ww.pits), known_safe=((0, 0),))

        def pre_hook(it, w, md, s=s, n=n, orc=orc, ww=ww):
            nonlocal w_glob, w_prob
            if orc.n_consistent == 0 or not orc.contient(w.pits):
                return
            cells = [k for k in md if k != "A1"]
            if not cells:
                return
            cands = [decode(k) for k in cells]
            poss = orc.possible_all(cands)
            post = orc.posterior_all(cands)
            for k in cells:
                c = decode(k)
                bel = md[k][0]
                if w_glob is None and bel > 0.0 and c not in poss:
                    kk, zz, uu, dd = compte(n, w, md, k, 'B')
                    if zz == 0:
                        w_glob = (s, it, k, bel, post[c], kk, zz, uu, dd,
                                  orc.n_consistent, percepts(w),
                                  sorted(label_of(x) for x in w.visited),
                                  sorted(label_of(x) for x in w.peeked))
                if w_prob is None and bel >= 1.0 and c not in poss:
                    kk, zz, uu, dd = compte(n, w, md, k, 'B')
                    w_prob = (s, it, k, bel, kk, zz, uu, dd, orc.n_consistent,
                              percepts(w), sorted(label_of(x) for x in w.visited),
                              sorted(label_of(x) for x in w.peeked))

        def hook(it, w, zone, md, mode, orc=orc):
            c = decode(zone)
            t = w.observed.get(c, "")
            orc.observe(c, 1 if "B" in t else 0)
            if mode == "sure" and zone != "A1":
                orc.forbid(c)

        run_agent(ww, hook=hook, pre_hook=pre_hook)

    print("=== TEMOIN D'INCOMPLETUDE GLOBALE ===")
    if not w_glob:
        print("  aucun trouve sur ce lot")
    else:
        (s, it, k, bel, post, kk, zz, uu, dd, nc, pc, vis, peek) = w_glob
        random.seed(s)
        ww = WumpusWorld(n=n)
        print(f"  monde seed={s}, a l'etape t={it} :")
        show_board(n, ww)
        print(f"  l'agent refuse d'entrer en {k} : croyance = {bel:.4f}")
        print(f"  enumeration exhaustive : P(fosse en {k}) = {post:.4f} "
              f"({nc} configurations encore compatibles, aucune ne met de fosse en {k})")
        print(f"  percepts connus : {pc}")
        print(f"  entrees : {vis}")
        print(f"  vues a distance : {peek}")
        print(f"  comptage local de {k} : k={kk} z={zz} u={uu} d={dd}")
        print("  => z=0 : AUCUN voisin traite ne dit 'pas de brise'. La regle")
        print("     locale de l'agent ne peut rien conclure. La certitude de")
        print("     l'etalon-or vient du comptage GLOBAL des m fosses : c'est")
        print("     exactement le pas que l'algorithme ne fait pas.")

    print()
    print("=== TEMOIN DE FAUSSE PROBABILITE (croyance 1.0, cellule sure) ===")
    if not w_prob:
        print("  aucun trouve sur ce lot")
    else:
        (s, it, k, bel, kk, zz, uu, dd, nc, pc, vis, peek) = w_prob
        random.seed(s)
        ww = WumpusWorld(n=n)
        print(f"  monde seed={s}, a l'etape t={it} :")
        show_board(n, ww)
        print(f"  l'agent affiche {bel:.4f} en {k} : il la croit surement dangereuse")
        print(f"  enumeration exhaustive : 0 des {nc} configurations compatibles")
        print(f"  n'y met de fosse. La cellule est CERTAINEMENT sure.")
        print(f"  percepts connus : {pc}")
        print(f"  entrees : {vis}   vues a distance : {peek}")
        print(f"  comptage local de {k} : k={kk} z={zz} u={uu} d={dd}")
        print("  => 1.0 est la SATURATION du compteur (tous les voisins ont")
        print("     signale la brise), pas une probabilite egale a 1.")


if __name__ == "__main__":
    cherche()
