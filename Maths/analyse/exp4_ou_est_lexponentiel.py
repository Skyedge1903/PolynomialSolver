"""
analyse/exp4_ou_est_lexponentiel.py
===================================
EXPERIENCE 4 -- Ou est cachee l'exponentielle.

Deux comptages, sur la MEME boucle (celle de Dev_wumpus.py) :

  (a) ce que fait l'agent LUI-MEME : n**2 iterations, ~n**2 appels d'oracle,
      tout en temps polynomial. C'est ce que la preuve de terminaison etablit.

  (b) ce que couterait une reponse EXACTE, c'est-a-dire decider soi-meme
      "cette cellule est-elle sure ?" a la place de l'oracle gratuit :
      enumeration de C(n**2 - 1, m) placements, m = densite * n**2.

On mesure aussi la FRACTION d'etapes ou l'agent doit passer par la branche
"prudente" (ligne 36-37) : ces etapes-la ne sont pas resolues par son
calcul, elles sont resolues par le JEUI qui lui donne la reponse.
"""

import math
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld                          # noqa: E402
from analyse.noyau import run_agent, ExactOracle             # noqa: E402

DENSITE = 0.25


def nb_configurations(n):
    m = max(1, int(round(DENSITE * n * n)))
    return math.comb(n * n - 1, m)


print("=== (b) Le cout d'une decision EXACTE : nombre de configurations ===")
print("  n   m    C(n^2-1, m)        temps de construction de l'etalon-or")
for n in range(3, 11):
    m = max(1, int(round(DENSITE * n * n)))
    t0 = time.perf_counter()
    if n <= 5:                      # au-dela, construire == exploser : on s'arrete
        o = ExactOracle(n=n, m=m)
        k = o.n_initial
        dt = time.perf_counter() - t0
        temps = f"{dt:>10.3f} s"
    else:
        k = nb_configurations(n)    # valeur theorique seulement, pas de construction
        temps = f"{'ABANDONNE (trop grand)':>10s} >10^3 s"
    print(f"  {n}  {m:2d}   {k:>18,d}   {temps}")

print()
print("Facteur multiplicatif entre n et n+1 :")
prev = None
for n in range(3, 11):
    k = nb_configurations(n)
    if prev:
        print(f"  n={n-1} -> {n} : x{k/prev:8.2f}")
    prev = k

print()
print("=== (a) La boucle de Dev_wumpus.py, elle, reste polynomial ===")
print("  n   iterations  appels_oracle  pas_prudents  %_prudent  cout_moyen  temps_total")
for n in range(3, 11):
    N = 400 if n <= 6 else 100
    it, orac, pr, costs = [], [], [], []
    random.seed(1)
    t0 = time.perf_counter()
    for _ in range(N):
        ww = WumpusWorld(n=n)
        st = run_agent(ww)
        it.append(st["iterations"])
        orac.append(st["percepts"] + st["probes"] + st["cautious"])
        pr.append(st["cautious"])
        costs.append(st["cost"])
    dt = time.perf_counter() - t0
    tot = sum(it)
    print(f"  {n}   {statistics.mean(it):6.1f}    {statistics.mean(orac):10.1f}"
          f"  {statistics.mean(pr):10.2f}  {100*statistics.mean(pr)/statistics.mean(orac):8.1f}%"
          f"  {statistics.mean(costs):9.2f}   {dt:6.2f}s/{N}mondes")

print()
print("Lecture : a gauche (boucle) tout est polynomial et meme tres exactement")
print("n**2. A droite (decider soi-meme) ca explose, facteur ~2 a 3 par pas de n.")
print("La boucle de Dev_wumpus.py ne fait JAMAIS le travail de la colonne (b) :")
print("elle le delegue a l'oracle `cautious_probe`, qui paie 1 unité de cout")
print("pour une reponse qui couterait C(n^2-1, m) operations a un calculateur.")
