"""
analyse/exp8_facture.py
=======================
EXPERIENCE 8 -- LA FACTURE : qui fait le travail exponentiel ?

A chaque etape, l'agent traite une cellule. Deux regimes :

  ENTREE   (ligne 31-34)  : il y va, parce que sa croyance est tombee a 0.
  PRUDENT  (ligne 36-37)  : il ne sait pas -> il demande a `cautious_probe`
                           la reponse, pour 1 unite de cout.

Pour chaque cellule ainsi traitee, on demande a l'etalon-or (enumeration
exhaustive des C(n^2-1, m) placements) ce que les percepts DEJA RECUS
impliquent logiquement :

  ENTAINE_SUR    : toutes les configurations coherentes la disent sans fosse.
                   -> l'agent AURAIT PU le demontrer. Il ne l'a pas fait :
                      c'est son incompletude. Le travail exponentiel est
                      externe, pas inexistant.
  ENTAINE_PUIT   : toutes les configurations coherentes la disent fossse.
                   -> LA question NP-complete, decidee par le monde, pas par
                      l'agent.
  INDETERMINIST  : 0 < P(fosse) < 1 -> meme un calculateur omniscient ne
                      peut pas trancher. La, l'oracle ne rend pas un service
                      de calcul : il fournit de l'INFORMATION NUE.

C'est cette table qui dit ou est passee l'exponentielle.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld                    # noqa: E402
from analyse.noyau import run_agent, ExactOracle       # noqa: E402


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


def campagne(n=4, nb=250):
    tot = dict(entree=0, prudent=0,
               entree_entaine_sur=0, entree_entaine_puit=0, entree_indet=0,
               prudent_entaine_sur=0, prudent_entaine_puit=0, prudent_indet=0,
               prudent_reel_fosse=0, prudent_reel_sur=0,
               verite_perdue=0)

    for s in range(1, nb + 1):
        random.seed(s)
        ww = WumpusWorld(n=n)
        orc = ExactOracle(n=n, m=len(ww.pits), known_safe=((0, 0),))

        def hook(it, w, zone, md, mode, orc=orc, w_true=ww.pits):
            c = decode(zone)
            if not orc.contient(w_true):
                tot["verite_perdue"] += 1
                return
            post = orc.posterior(c)
            if post is None:
                return
            cle = "entree" if (mode == "sure" and zone != "A1") else \
                  ("prudent" if mode == "prudent" else None)
            if cle is None:
                pass
            else:
                tot[cle] += 1
                if post == 0.0:
                    tot[f"{cle}_entaine_sur"] += 1
                elif post == 1.0:
                    tot[f"{cle}_entaine_puit"] += 1
                else:
                    tot[f"{cle}_indet"] += 1
                if cle == "prudent":
                    if c in w_true:
                        tot["prudent_reel_fosse"] += 1
                    else:
                        tot["prudent_reel_sur"] += 1
            t = w.observed.get(c, "")
            orc.observe(c, 1 if "B" in t else 0)
            if mode == "sure" and zone != "A1":
                orc.forbid(c)

        run_agent(ww, hook=hook)
    return tot


print("n = 4 : 250 mondes. Ce que l'agent DELAISSER a l'oracle, et ce que la")
print("logique seule aurait deja pu decider a cet instant.\n")

for n, nb in [(4, 250)]:
    t = campagne(n=n, nb=nb)
    print(f"--- n = {n}, {nb} mondes (controle verite perdue = {t['verite_perdue']}) ---")
    e = max(1, t["entree"])
    p = max(1, t["prudent"])
    print(f"  cellules TRAITEES EN ENTRANT      : {t['entree']}")
    print(f"     dont ENTAINE_SUR  (prouvable)  : {t['entree_entaine_sur']:5d} "
          f"= {100*t['entree_entaine_sur']/e:5.1f}%  (normal : il est entre)")
    print(f"     dont ENTAINE_PUIT              : {t['entree_entaine_puit']:5d}")
    print(f"     dont INDETERMINE                : {t['entree_indet']:5d} "
          f"= {100*t['entree_indet']/e:5.1f}%")
    print(f"  cellules CONFIEES A L'ORACLE      : {t['prudent']}")
    print(f"     dont ENTAINE_SUR  (prouvable!)  : {t['prudent_entaine_sur']:5d} "
          f"= {100*t['prudent_entaine_sur']/p:5.1f}%  <- travail exponentiel externe")
    print(f"     dont ENTAINE_PUIT (prouvable!)  : {t['prudent_entaine_puit']:5d} "
          f"= {100*t['prudent_entaine_puit']/p:5.1f}%  <- la question NP-difficile")
    print(f"     dont INDETERMINE                : {t['prudent_indet']:5d} "
          f"= {100*t['prudent_indet']/p:5.1f}%  <- information nue, pas du calcul")
    print(f"  parmi celles confiees a l'oracle, reellement une fosse : "
          f"{t['prudent_reel_fosse']} ({100*t['prudent_reel_fosse']/p:.1f}%)")
    print()
    print("Lecture : l'agent ne calcule pas la reponse, il la RECLAME.")
    print("La part 'ENTAINE_*' est le calcul qu'il ne fait pas ; la part")
    print("'INDETERMINE' est le fait qu'aucun calcul ne pouvait fournir.")
