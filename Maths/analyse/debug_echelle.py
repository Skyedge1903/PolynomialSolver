"""
analyse/debug_echelle.py
=========================
Debug : pourquoi mon reseau de contraintes (echelle.propager) derive-t-il
plus que l'etalon-or (noyau.ExactOracle) ?

Sur la PREMIERE violation trouvee, on imprime :
  * l'etat de connaissance,
  * une modelisation `cfg` de l'enumeration qui contient une fosse en x,
  * pour chaque contrainte de l'enumeration, si `cfg` la satisfait,
  * pour chaque clause de mon reseau, si `cfg` la satisfait.
La contrainte que mon reseau exprime MAL saute aux yeux.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import lib.wumpus2 as libwumpus                              # noqa: E402
from analyse.noyau import run_agent, ExactOracle             # noqa: E402
from analyse.echelle import (clauses_depuis, niveau_est_sur,  # noqa: E402
                             neighbours)


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


def lab(c):
    return chr(c[0] + 65) + chr(c[1] + 49)


def campagne(n=4, nb=45):
    for s in range(1, nb + 1):
        random.seed(s)
        ww = libwumpus.WumpusWorld(n=n)
        m = len(ww.pits)
        orc = ExactOracle(n=n, m=m, known_safe=((0, 0),))

        def pre_hook(it, w, md, orc=orc, n=n, m=m, s=s):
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
            u0, clauses = clauses_depuis(n, known_safe, brise, pouvant)
            for c in cells:
                # une VIOLATION = mon reseau conclut alors que l'enumeration
                # ne conclut PAS. On teste la direction FOSSE : la fosse en c
                # reste possible (c in poss) ET non forcee (post[c] != 1).
                if c not in poss or c in orc.forced_all(cells):
                    continue
                if niveau_est_sur(n, m, u0, clauses, pouvant, c, 1):
                    montrer(w, orc, n, m, c, known_safe, brise, pouvant,
                            u0, clauses, s, it, "SUR")
                    return True
                from analyse.echelle import niveau_est_fosse
                if niveau_est_fosse(n, m, u0, clauses, pouvant, c, 1):
                    montrer(w, orc, n, m, c, known_safe, brise, pouvant,
                            u0, clauses, s, it, "FOSSE")
                    return True
            return False

        found = [False]

        def hook(it, w, zone, md, mode, orc=orc):
            if found[0]:
                return
            c = decode(zone)
            t = w.observed.get(c, "")
            orc.observe(c, 1 if "B" in t else 0)
            if mode == "sure" and zone != "A1":
                orc.forbid(c)

        def pre_wrap(it, w, md):
            if found[0]:
                return
            if pre_hook(it, w, md):
                found[0] = True

        run_agent(ww, hook=hook, pre_hook=pre_wrap)
        if found[0]:
            return


def montrer(w, orc, n, m, c, known_safe, brise, pouvant, u0, clauses, s, it,
             sens="SUR"):
    print(f"VIOLATION ({sens}) : monde seed={s} etape t={it}")
    if sens == "SUR":
        print(f"  mon reseau dit 'la cellule {lab(c)} est SURE' ;")
        print(f"  l'enumeration a des modeles avec une fosse en {lab(c)}.")
        cfg = next(iter(cf for cf in orc.configs if c in cf))
    else:
        print(f"  mon reseau dit 'la cellule {lab(c)} est UNE FOSSE' ;")
        print(f"  l'enumeration a des modeles SANS fosse en {lab(c)}.")
        cfg = next(iter(cf for cf in orc.configs if c not in cf))
    print(f"  un tel modele : fosses = {sorted(lab(v) for v in cfg)}"
          f"  (|P| = {len(cfg)}, m = {m})")
    print(f"  verite du monde : {sorted(lab(v) for v in w.pits)}, "
          f"wumpus {lab(w.wumpus)}")
    print(f"  connues_sures   : {sorted(lab(v) for v in known_safe)}")
    print(f"  pouvant_fosse   : {sorted(lab(v) for v in pouvant)}")
    print(f"  brise observee  : " +
          ", ".join(f"{lab(k)}={v}" for k, v in sorted(brise.items())))
    print()
    print("  CONTROLE du modele par les DEUX systemes, contrainte par contrainte :")
    for cc, b in sorted(brise.items()):
        hit_enum = any(v in cfg for v in neighbours(n, cc))
        nb_dec = [v for v in neighbours(n, cc) if v in pouvant]
        if b == 0:
            ma = all(v not in cfg for v in nb_dec)
            flag = "OK" if (hit_enum == ma) else "<<< DIVERGENCE"
            print(f"    {lab(cc)} B=0 : enumeration {not hit_enum!s:5s} | "
                  f"mon reseau {ma!s:5s}  {flag}")
            if not ma and hit_enum is False:
                print(f"        -> mon reseau interdit des cellules qui ne sont "
                      f"pas dans `pouvant` : voisins={sorted(lab(v) for v in neighbours(n, cc))}")
        else:
            clause = next((cl for cl in clauses
                           if set(cl) <= set(nb_dec)), None)
            hit_me = any(v in cfg for v in nb_dec)
            flag = "OK" if (hit_enum == hit_me) else "<<< DIVERGENCE"
            print(f"    {lab(cc)} B=1 : enumeration {hit_enum!s:5s} | "
                  f"mon reseau {hit_me!s:5s}  {flag}")
            if hit_enum and not hit_me:
                print(f"        -> la brise est expliquee par une fosse hors de "
                      f"`pouvant` : {sorted(lab(v) for v in cfg & set(neighbours(n, cc)))}")
    print()
    print("  clauses de mon reseau :",
          [sorted(lab(v) for v in cl) for cl in clauses])


if __name__ == "__main__":
    campagne()
