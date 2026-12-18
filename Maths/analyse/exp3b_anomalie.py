"""
analyse/exp3b_anomalie.py
=========================
Diagnostic : d'ou vient l'ecart maximal de 282 observe dans exp3 ?
On piste la valeur maximale de ma_dimension[x][0] (la "probabilite" de
brise/fosse) sur beaucoup de mondes, et on dump la sequence de mises a
jour de la cellule culprit.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld        # noqa: E402
from analyse.noyau import run_agent        # noqa: E402


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


best = {"max": 0.0, "seed": None, "n": None}
trace_best = []

for n in (3, 4, 5):
    for s in range(1, 400):
        random.seed(s)
        ww = WumpusWorld(n=n)
        mx = [0.0]

        def hook(it, w, zone, md, mode, n=n, s=s):
            for k, v in md.items():
                if v[0] > mx[0]:
                    mx[0] = v[0]

        run_agent(ww, hook=hook)
        if mx[0] > best["max"]:
            best = {"max": mx[0], "seed": s, "n": n}
            # re-joue en enregistrant l'historique complet
            random.seed(s)
            ww2 = WumpusWorld(n=n)
            hist = []

            def hook2(it, w, zone, md, mode):
                top = max(md.items(), key=lambda kv: kv[1][0])
                hist.append((it, zone, mode, top[0], top[1][0]))

            run_agent(ww2, hook=hook2)
            trace_best = (s, n, sorted(ww2.pits), hist)

print("valeur MAXIMALE de ma_dimension[x][0] observee :", best)
print()
if trace_best:
    s, n, pits, hist = trace_best
    print(f"monde coupable : seed={s} n={n} fosses={pits}")
    for (it, zone, mode, lab, val) in hist:
        print(f"  t={it:2d} traite={zone} mode={mode:8s} "
              f"plus_grosse_croyance={lab} valeur={val:.4f}")

print()
print("Question : une 'probabilite' peut-elle depasser 1, et meme 282 ?")
print("Si oui, le champ [0] de ma_dimension n'est PAS une probabilite :")
print("c'est un compteur normalise. A demontrer formellement dans le rapport.")
