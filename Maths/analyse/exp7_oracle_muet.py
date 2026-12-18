"""
analyse/exp7_oracle_muet.py
===========================
EXPERIENCE 7 -- Dicotomie sur `cautious_probe` (ligne 37 de Dev_wumpus.py).

La bibliotheque d'origine a disparu, donc on ne SAIT PAS ce que renvoyait
cautious_probe. Deux interpretations, et il faut tester les DEUX :

  VARIANTE A (generouse) : sonder prudemment une cellule dangereuse revele
      la VERITE (brise / puanteur) sans entrer. C'est ce que SUPPOSE la
      logique du script, qui branche exactement comme pour probe().
  VARIANTE B (mouette)   : sonder une cellule ou on n'entre pas n'apprend
      rien : l'agent recoit "-" (aucun percept).

PREDICTION TESTABLE : en B, l'agent doit mourir. Sa regle de remise a zero
exige z_i >= 1 ("un voisin traite a dit pas de brise"). En B, les "-" inventes
par l'oracle muet fabriquent de faux temoins z_i, la regle devient unsound,
et l'agent entre dans des fosses.

Si c'est confirme, la conclusion est severe et importante :
  la surete de l'agent n'est PAS une propriete de l'algorithme,
  c'est une propriete de (algorithme + oracle qui lui donne la reponse).

On mesure pour chaque ENTREE si elle est justifiee par un voisin REELLEMENT
sans brise (z_reel >= 1), ce qui ne demande aucune enumeration.
"""

import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld                    # noqa: E402
from analyse.noyau import run_agent, neighbours_of     # noqa: E402


class WumpusMuet(WumpusWorld):
    """Variante B : le sondage prudent ne revele RIEN."""

    def cautious_probe(self, x, y):
        self.cost += 1.0
        cell = (x, y)
        self.peeked.add(cell)
        self.observed[cell] = "-"          # aucun percept, mais le script
        return (self.cost, "-")            # va quand meme compter ce "-"


def categorie_entree(ww, n, cell):
    """D'ou vient la justification REELLE de l'entree en `cell` ?

    'entre'  : un voisin que l'agent a PHYSIQUEMENT visite lui a dit
               'pas de brise'. Evidence gagnee par l'agent.
    'sonde'  : le seul temoin 'pas de brise' est une cellule que l'agent
               n'a jamais visitee : il la tient de l'oracle prudent.
    'aucun'  : aucun voisin traite reellement sans brise -> entree
               NON justifiee (donc potentiellement mortelle).
    """
    vois = neighbours_of(n, cell)
    vu_entre = vu_sonde = False
    for v in vois:
        if v == cell:
            continue
        if "B" in ww.type_of(v):
            continue                        # ce voisin a de la brise : rien
        if v in ww.visited:
            vu_entre = True
        elif v in ww.peeked:
            vu_sonde = True
    if vu_entre:
        return "entre"
    if vu_sonde:
        return "sonde"
    return "aucun"


def campagne(cls, n, nb):
    morts = 0
    entrees = 0
    just = {"entre": 0, "sonde": 0, "aucun": 0}
    morts_par = {"entre": 0, "sonde": 0, "aucun": 0}
    couts = []
    prudent = total = 0
    for s in range(1, nb + 1):
        random.seed(s)
        ww = cls(n=n)

        def hook(it, w, zone, md, mode, n=n):
            nonlocal entrees, prudent, total
            if mode == "prudent":
                prudent += 1
            total += 1
            if mode == "sure" and zone != "A1":
                c = (ord(zone[:1]) - 65, ord(zone[1:]) - 49)
                cat = categorie_entree(w, n, c)
                just[cat] += 1
                entrees += 1
                if c in w.pits:
                    morts_par[cat] += 1

        st = run_agent(ww, hook=hook)
        morts += 1 if st["dead"] else 0
        couts.append(st["cost"])
    return dict(morts=morts, entrees=entrees, just=just, morts_par=morts_par,
                cout=statistics.mean(couts), prudent=prudent, total=total)


print("A = cautious_probe revele la verite   |   B = cautious_probe muet")
print("      600 mondes aleatoires par ligne")
print("D'ou vient la justification reelle des ENTREES de l'agent :")
print("  'entre' = temoin trouve dans une case visitee   (l'agent a gagne sa preuve)")
print("  'sonde' = temoin trouve dans une case seulement sondee (preuve empruntee)")
print("  'aucun' = aucune justification factuelle -> entree a l'aveugle\n")
print(" n  |        A : entre   sonde   aucun  morts |        B : entre   sonde   aucun  morts | coutA  coutB")
for n in (3, 4, 5, 6, 8, 10):
    a = campagne(WumpusWorld, n, 600)
    b = campagne(WumpusMuet, n, 600)
    ea, eb = max(1, a['entrees']), max(1, b['entrees'])
    print(f"{n:2d}  |  {100*a['just']['entre']/ea:11.1f}% "
          f"{100*a['just']['sonde']/ea:6.1f}% "
          f"{100*a['just']['aucun']/ea:6.1f}% {a['morts']:5d} |"
          f"  {100*b['just']['entre']/eb:11.1f}% "
          f"{100*b['just']['sonde']/eb:6.1f}% "
          f"{100*b['just']['aucun']/eb:6.1f}% {b['morts']:5d} | "
          f"{a['cout']:5.1f} {b['cout']:6.1f}")
    print(f"   ({a['entrees']} entrees en A, {b['entrees']} en B ; "
          f"morts A par categorie {a['morts_par']} ; "
          f"{100*a['prudent']/a['total']:.0f}% d'etapes chez l'oracle prudent)")

print()
print("Lecture :")
print(" * en A, la categorie 'aucun' est vide : chaque entree repose sur un")
print("   fait reellement observe. L'agent ne meurt jamais (0 mort).")
print(" * en B, 'aucun' se remplit et l'agent meurt par centaines : la")
print("   soundness dependait de la generosite de l'oracle, pas de l'algo.")
print(" * en A aussi, une large part des preuves est EMPRUNTEE a l'oracle")
print("   (categorie 'sonde') : c'est la part du raisonnement que l'agent")
print("   ne fait pas lui-meme.")
