"""
analyse/exp3_exactitude.py
==========================
EXPERIENCE 3 -- LA question : l'agent de Dev_wumpus.py fait-il une
inférence EXACTE, ou seulement une inférence APPROCHÉE ?

On compare, à chaque instant de décision et pour chaque cellule encore en
course, deux choses :

  CROYANCE DE L'AGENT   ma_dimension[x][0]   (le nombre qu'il calcule)
  ÉTALON-OR             P(x contient une fosse | tout ce qui est su),
                        calculé par énumération EXHAUSTIVE des placements
                        de m fosses compatibles avec les percepts.

Et on compte cinq événements :

  VERITE PERDUE     l'énumération a perdu la vraie configuration
                    -> mon oracle est mal alimente : TOUS les autres
                    chiffres sont a jeter. C'est le controle qualite.
  FATAL             l'agent ENTRE dans une cellule qui contient vraiment une fosse
  INSOUND           l'agent declare p=0 (sur) alors qu'une fosse y est possible
  INCOMPLETE        l'étalon-or PROUVE qu'une cellule est sure, mais l'agent
                    ne le voit pas (p > 0) -> il doit passer par l'oracle
                    gratuit cautious_probe
  ERREUR            ecart |croyance - posterieur|

Prédiction théorique, si l'algorithme est un prouveur SOUND mais INCOMPLETE :
  VERITE PERDUE = 0, FATAL = 0, INSOUND = 0, INCOMPLETE >> 0, ERREUR > 0.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld                        # noqa: E402
from analyse.noyau import (run_agent, ExactOracle,         # noqa: E402
                           possible_uncounted)


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


def run_one(n, seed):
    random.seed(seed)
    ww = WumpusWorld(n=n)
    m = len(ww.pits)
    orc = ExactOracle(n=n, m=m, known_safe=((0, 0),))
    M = dict(fatal=0, entrees=0, insound=0, insound_unc=0, incomplete=0,
             cells=0, somme_err=0.0, err_max=0.0, prudent=0, decisions=0,
             configs_init=orc.n_initial, verite_perdue=0, min_configs=10**18,
             belief1_post0=0)

    def pre_hook(it, w, md):
        # AUTO-CONTROLE : la verite du monde doit rester parmi les
        # configurations compatibles. Sinon mon oracle est mal alimente.
        if not orc.contient(w.pits):
            M["verite_perdue"] += 1
        M["min_configs"] = min(M["min_configs"], orc.n_consistent)
        if orc.n_consistent == 0:
            return
        cells = [decode(k) for k in md if k != "A1"]
        if not cells:
            return
        post = orc.posterior_all(cells)
        poss = orc.possible_all(cells)
        entered = set(getattr(w, "visited", set()))
        obs_b = {c: (1 if "B" in w.observed[c] else 0)
                 for c in getattr(w, "observed", {})}
        unc = possible_uncounted(n, obs_b, entered)
        for k in md:
            if k == "A1":
                continue
            c = decode(k)
            bel = md[k][0]
            M["cells"] += 1
            e = abs(bel - post[c])
            M["somme_err"] += e
            M["err_max"] = max(M["err_max"], e)
            if bel == 0.0:                      # l'agent pretend : sur
                if c in poss:
                    M["insound"] += 1
                if c in unc:
                    M["insound_unc"] += 1
            else:                               # l'agent hesitate encore
                if c not in poss:               # ... mais l'oracle sait
                    M["incomplete"] += 1
                if bel >= 1.0 and post[c] == 0.0:
                    M["belief1_post0"] += 1

    def hook(it, w, zone, md, mode):
        c = decode(zone)
        if mode == "prudent":
            M["prudent"] += 1
        else:
            M["decisions"] += 1
            if zone != "A1":
                M["entrees"] += 1
                if c in ww.pits:
                    M["fatal"] += 1
        t = w.observed.get(c, "")
        orc.observe(c, 1 if "B" in t else 0)
        if mode == "sure" and zone != "A1":
            orc.forbid(c)

    run_agent(ww, hook=hook, pre_hook=pre_hook)
    return M


def main():
    for n, nb in [(3, 400), (4, 150), (5, 8)]:
        T = {}
        err_max = 0.0
        min_cfg = 10**18
        for s in range(1, nb + 1):
            M = run_one(n, s)
            err_max = max(err_max, M["err_max"])
            min_cfg = min(min_cfg, M["min_configs"])
            for k, v in M.items():
                if k in ("err_max", "min_configs"):
                    continue
                T[k] = T.get(k, 0) + v
        print(f"=== n = {n} : {nb} mondes aleatoires ===")
        print(f"  CONTROLE  verite du monde perdue par l'oracle : {T['verite_perdue']}"
              f"   (doit etre 0)")
        print(f"  CONTROLE  minimum de configurations restantes : {min_cfg}"
              f"   (doit etre >= 1)")
        print(f"  configurations de depart par monde            : "
              f"{T['configs_init']//nb}")
        print(f"  couples (cellule, etape) observes             : {T['cells']}")
        print(f"  FATAL      agent entre dans une vraie fosse   : {T['fatal']}")
        print(f"  INSOUND    p=0 alors que fosse possible       : {T['insound']}")
        print(f"  INSOUND    idem, logique seche sans cardinal : {T['insound_unc']}")
        print(f"  INCOMPLETE oracle prouve sur, agent non       : {T['incomplete']}")
        print(f"  croyance = 1.0 mais posterieur = 0            : {T['belief1_post0']}")
        print(f"  etapes en mode prudent (oracle gratuit)       : "
              f"{T['prudent']} / {T['prudent'] + T['decisions']}")
        print(f"  ecart MOYEN |croyance - posterieur|           : "
              f"{T['somme_err']/max(1, T['cells']):.4f}")
        print(f"  ecart MAXIMUM observe                         : {err_max:.4f}")
        print(f"  taux d'entrees reellement risquées            : "
              f"{T['fatal']}/{max(1, T['entrees'])}")
        print()


if __name__ == "__main__":
    main()
