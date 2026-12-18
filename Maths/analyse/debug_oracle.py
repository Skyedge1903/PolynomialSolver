"""
analyse/debug_oracle.py
=======================
Debug : a quel instant exact l'etalon-or perd la VERITE du monde ?
Si ca arrive, c'est que les percepts que je lui donne ne sont pas ceux
que l'agent recoit vraiment (ou pas dans le bon ordre).
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld                    # noqa: E402
from analyse.noyau import run_agent, ExactOracle       # noqa: E402


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


for n in (3, 4):
    for s in range(1, 40):
        random.seed(s)
        ww = WumpusWorld(n=n)
        orc = ExactOracle(n=n, m=len(ww.pits), known_safe=((0, 0),))
        etat = {"alive": True}

        def hook(it, w, zone, md, mode, n=n, s=s):
            if not etat["alive"]:
                return
            avant = orc.n_consistent
            verite_avant = orc.contient(w.pits)
            c = decode(zone)
            t = w.observed.get(c, "")
            orc.observe(c, 1 if "B" in t else 0)
            if mode == "sure" and zone != "A1":
                orc.forbid(c)
            apres = orc.n_consistent
            verite_apres = orc.contient(w.pits)
            if not verite_apres:
                etat["alive"] = False
                print(f"PERTE n={n} seed={s} it={it} zone={zone} mode={mode}")
                print(f"   verite (fosses)   = {sorted(w.pits)}")
                print(f"   brise_reelle(zone)= {any(v in w.pits for v in [(c[0]+1,c[1]),(c[0]-1,c[1]),(c[0],c[1]+1),(c[0],c[1]-1)])}")
                print(f"   chaine recue      = {t!r}")
                print(f"   configs {avant} -> {apres}")
                print(f"   percepts deja connus : " +
                      ", ".join(f"{chr(a+65)}{b+1}={'B' if 'B' in tt else '-'}"
                                for (a, b), tt in sorted(w.observed.items())))
                print(f"   visited  = {sorted(w.visited)}")
                print(f"   peeked   = {sorted(w.peeked)}")
                print(f"   wumpus   = {w.wumpus}  vivant={w.wumpus_alive}")
                print()

        run_agent(ww, hook=hook)
        if not etat["alive"]:
            break
    if not etat["alive"]:
        break
else:
    print("Aucune perte : l'oracle est bien alimente.")
