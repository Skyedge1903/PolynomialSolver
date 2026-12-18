"""
analyse/exp2_trace.py
=====================
EXPERIENCE 2 -- Une trace complete d'un monde, pour voir ce que l'agent
FAIT vraiment : ordre d'entree, ce qu'il croit (p_puit, p_puanteur) au
moment de decider, et la verite du monde.

Objectif : savoir si l'agent entre deja dans des cellules ou il y a une
fosse (donc s'il se trompe), et si oui, pourquoi le compteur de morts
reste a zero.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld              # noqa: E402
from analyse.noyau import run_agent, label       # noqa: E402


def trace(n=4, seed=7, n_mondes=6):
    for s in range(seed, seed + n_mondes):
        random.seed(s)
        ww = WumpusWorld(n=n)
        pits = ww.pits
        events = []

        croyance = {}

        def pre_hook(it, w, md):
            # LA croyance au moment de decider (avant l'oracle et avant les
            # mises a jour de l'iteration : la branche 'W' reinitialise toutes
            # les puanteurs, ce qui fausse toute lecture faite apres coup).
            for k, v in md.items():
                croyance[(it, k)] = (v[0], v[1], v[2], v[3])

        def hook(it, w, zone, md, mode):
            x, y = ord(zone[:1]) - ord('A'), ord(zone[1:]) - ord('1')
            events.append((it, zone, mode, croyance.get((it, zone), ()),
                           w.type_of((x, y)) if not w.dead else "X"))

        st = run_agent(ww, hook=hook, pre_hook=pre_hook)

        print(f"=== monde seed={s}  n={n} ===")
        grille = []
        for j in range(n):
            ligne = ""
            for i in range(n):
                c = (i, j)
                if c == (0, 0):
                    ligne += " S "
                elif c in pits:
                    ligne += " X "
                elif c == ww.wumpus:
                    ligne += " W "
                else:
                    ligne += " . "
            grille.append(ligne)
        print("  carte   (S depart, X fosse, W wumpus) :")
        for k, g in enumerate(grille):
            print(f"          {chr(k+ord('1'))}{g}")
        print(f"  stats   : {st['iterations']} iterations, "
              f"{st['percepts']} get_percepts, {st['probes']} probe, "
              f"{st['cautious']} cautious_probe, mort={st['dead']}")
        print("  ordre de traitement (croire -> reel) :")
        for (it, zone, mode, croy, reel) in events[:20]:
            ent = "ENTREE" if mode == "sure" else "prudent"
            print(f"    t={it:2d} {zone} {ent:8s} croit(p_b={croy[0]:.4f} "
                  f"p_s={croy[1]:.4f})  reel={reel}")
        print()


if __name__ == "__main__":
    trace(n=4, seed=1, n_mondes=6)
