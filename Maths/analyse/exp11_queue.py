"""
analyse/exp11_queue.py
======================
EXPERIENCE 11 -- LA QUEUE DE LA DISTRIBUTION, et la densite qui la fait grossir.

exp10 mesurait la largeur sur un ECHANTILLON de faits : la queue (les faits
durs) etait presque jamais tiree. Ici on passe en revue TOUS les faits decides,
avec un plafond de largeur, et on compte combien de faits le plafonnent.

Puis on fait varier la densite de fosses : c'est la ou la difficulte se
deplace. Trop peu de fosses : presque tout est decide localement. Trop :
les contraintes deviennent contradictoires ou triviales. Entre les deux, la
queue s'epaissit.

Plafond de largeur = 5. Un fait qui atteint le plafond est compte dans
"TAUPE" : c'est lui qui porte l'exponentielle.
"""

import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import lib.wumpus2 as libwumpus                             # noqa: E402
from analyse.echelle import clauses_depuis, largeur_refutation   # noqa: E402
from analyse.noyau import ExactOracle, run_agent            # noqa: E402

PLAFOND = 4


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


def tous_les_faits(n, nb_mondes, densite):
    """Faits decides par l'enumeration, au premier instant ou ils le sont."""
    faits = []
    vus = set()
    for s in range(1, nb_mondes + 1):
        random.seed(s)
        ww = libwumpus.WumpusWorld(n=n, pit_density=densite)
        m = len(ww.pits)
        orc = ExactOracle(n=n, m=m, known_safe=((0, 0),))
        if m == 0 or m >= n * n - 1:
            continue

        def pre_hook(it, w, md, orc=orc, s=s, n=n, m=m):
            if orc.n_consistent == 0 or not orc.contient(w.pits):
                return
            cells = [decode(k) for k in md if k != "A1"]
            if not cells:
                return
            poss = orc.possible_all(cells)
            post = orc.posterior_all(cells)
            known_safe = set(w.visited) | {(0, 0)}
            brise = {c: (1 if "B" in w.observed[c] else 0) for c in w.observed}
            pouvant = {(a, b) for a in range(n) for b in range(n)} - known_safe
            for c in cells:
                if c not in poss:
                    verdict = "SUR"
                elif c in orc.forced_all(cells):
                    verdict = "FOSSE"
                else:
                    continue
                if (s, c) in vus:
                    continue
                vus.add((s, c))
                faits.append((n, m, frozenset(known_safe),
                              frozenset(brise.items()),
                              frozenset(pouvant), c, verdict))

        def hook(it, w, zone, md, mode, orc=orc):
            c = decode(zone)
            t = w.observed.get(c, "")
            orc.observe(c, 1 if "B" in t else 0)
            if mode == "sure" and zone != "A1":
                orc.forbid(c)

        run_agent(ww, hook=hook, pre_hook=pre_hook)
    return faits


def LargeurMax(faits, plafond=PLAFOND):
    hist = {k: 0 for k in range(0, plafond + 1)}
    taupe = 0
    appels = 0
    t0 = time.perf_counter()
    for f in faits:
        n, m, ks, bi, und, c, verdict = f
        u0, clauses = clauses_depuis(n, set(ks), dict(bi), set(und))
        L, na = largeur_refutation(n, m, u0, clauses, set(und), c, verdict,
                                   largeur_max=plafond)
        appels += na
        if L is None:
            taupe += 1
        else:
            hist[L] += 1
    return hist, taupe, appels, time.perf_counter() - t0


def rapport(titre, faits):
    hist, taupe, appels, dt = LargeurMax(faits)
    tot = len(faits)
    cum = 0
    ligne = []
    for k in sorted(hist):
        cum += hist[k]
        ligne.append(f"L{k}:{hist[k]}")
    print(f"{titre}  ({tot} faits, {appels:,} propagations, {dt:.1f} s)")
    print("      " + "  ".join(ligne) +
          f"   TAUPE(>{PLAFOND}): {taupe} ({100*taupe/max(1,tot):.1f}%)")
    if tot:
        print(f"      cumule <=L1 : {100*(hist[0]+hist[1])/tot:5.1f}%   "
              f"cumule <=L2 : {100*(hist[0]+hist[1]+hist[2])/tot:5.1f}%")


if __name__ == "__main__":
    print("QUEUE DE LA DISTRIBUTION des largeurs de preuve (plafond "
          f"{PLAFOND}).\n")
    print("--- densite de fosses par defaut (0.25), tous les faits ---")
    for n, nb in [(3, 300), (4, 120)]:
        rapport(f"  n={n}, 300 mondes:" if n == 3 else f"  n={n}, 120 mondes:",
                tous_les_faits(n, nb, 0.25))

    print()
    print("--- balayage de densite a n = 5 (60 mondes par densite) ---")
    for rho in (0.08, 0.12, 0.16, 0.20, 0.24, 0.28, 0.32):
        rapport(f"  n=5 rho={rho:.2f} :", tous_les_faits(5, 30, rho))

