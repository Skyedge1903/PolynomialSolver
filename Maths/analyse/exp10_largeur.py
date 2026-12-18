"""
analyse/exp10_largeur.py
========================
EXPERIENCE 10 -- LARGEUR DE PREUVE, l'unite qui remplace les "niveaux".

Pour chaque fait que l'enumeration sait decider, on mesure la plus petite
LARGEUR L (nombre de cellules qu'il faut explorer en analyse de cas, en plus
de la propagation) qui permet de le prouver :

    L = 0   propagation seche : polynomial. Inclut la regle du script.
    L = 1   on explore une cellule de plus (2 cas)
    ...
    L = A   analyse de cas complete (A = cellules indeterminees) : c'est
            l'enumeration, donc exponentiel.

COUT d'une largeur L : ~ C(A, L) * 2^L propagations. C'est la pente reelle
du chemin "local -> global".

AUTO-CONTROLE : si un fait est reellement decide, L = A doit le retrouver.
Un fait qui ressort `None` avec L pousse jusqu'a A signifie que mon module
de propagation est faux (ou que l'etalon-or ment).
"""

import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyse.echelle import clauses_depuis, largeur_refutation   # noqa: E402
from analyse.exp9_echelle import collecter                       # noqa: E402

ECHANTILLON = {"n3": 120, "n4": 20}


def campagne(n, nb_mondes, echelle):
    faits, indet, niv0 = collecter(n, nb_mondes)
    if not faits:
        return
    random.seed(99)
    pris = random.sample(faits, min(echelle, len(faits)))
    hist = {}
    appels = 0
    non_trouves = []
    temps_tot = 0.0
    for f in pris:
        nn, m, ks, bi, und, c, verdict = f
        brise = dict(bi)
        u0, clauses = clauses_depuis(nn, set(ks), brise, set(und))
        t0 = time.perf_counter()
        L, napp = largeur_refutation(nn, m, u0, clauses, set(und), c, verdict,
                                     largeur_max=6)
        temps_tot += time.perf_counter() - t0
        appels += napp
        if L is None:
            non_trouves.append((c, verdict, len(set(und))))
        hist[L] = hist.get(L, 0) + 1

    print(f"=== n = {n} : {len(pris)} faits decides (sur {len(faits)} "
          f"disponibles) ===")
    tot = len(pris)
    cum = 0
    for L in sorted(hist, key=lambda z: (z is None, z)):
        cum += hist[L]
        nom = ("propagation seche (contient la regle du script)" if L == 0 else
               f"{L} cellules explorees" if L is not None else
               "NON TROUVE sous largeur 8")
        print(f"   largeur {str(L):>4} : {hist[L]:4d} faits "
              f"({100*hist[L]/tot:5.1f}%)  cumul {100*cum/tot:5.1f}%   {nom}")
    print(f"   propations effectuees : {appels:,}  en {temps_tot:.1f} s")
    if non_trouves:
        # controle : on remonte jusqu'a la largeur totale sur ces faits
        print("   controle de fermeture sur les faits non trouves :")
        for (c, verdict, A) in non_trouves[:4]:
            for f in pris:
                if f[5] == c and f[6] == verdict:
                    nn, m, ks, bi, und, cc, vv = f
                    u0, clauses = clauses_depuis(nn, set(ks), dict(bi), set(und))
                    t0 = time.perf_counter()
                    A2 = len(set(und)) - 1          # analyse de cas complete
                    L, napp = largeur_refutation(nn, m, u0, clauses, set(und),
                                                 cc, vv, k_seul=A2)
                    dt = time.perf_counter() - t0
                    print(f"      cellule {cc} ({verdict}), {A2} cellules "
                          f"explorees = analyse complete : refutation="
                          f"{L is not None} en {dt:.1f} s "
                          f"({napp:,} propagations)")
                    break
    print()


if __name__ == "__main__":
    print("LARGEUR DE PREUVE : combien de cellules il faut explorer, en plus")
    print("de la propagation, pour retrouver ce que l'enumeration sait deja.")
    print("Le chiffre qui compte est la MAXIMALE : c'est elle qui decide du")
    print("cout de la fermeture, ~ C(A, Lmax) * 2^Lmax avec A ~ n^2.\n")
    campagne(3, 150, 436)
    campagne(4, 150, 200)
    campagne(5, 40, 40)
