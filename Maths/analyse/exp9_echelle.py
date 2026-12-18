"""
analyse/exp9_echelle.py
=======================
EXPERIENCE 9 -- MESURE DE L'ECHELLE (definitions dans analyse/echelle.py).

Pour chaque instant de chaque monde, on demande :
  (a) a l'etalon-or (enumeration) ce qui est REELLEMENT decide ;
  (b) a chaque niveau de l'echelle, s'il retrouve le meme fait.

Trois mesures :
  1. DISTRIBUTION du plus petit niveau qui retrouve un fait deja decide par
     l'enumeration  -> ou se situe la difficulte reelle.
  2. FERMETURE : sur les faits les plus durs, jusqu'ou faut-il monter, et a
     quel prix (temps)  -> la forme de la pente vers l'exponentiel.
  3. SOUNDNESS : sur des cellules que l'enumeration ne sait PAS trancher
     (0 < posterieur < 1), aucun niveau ne doit pretendre conclure.
     Si ca arrive, c'est mon code de niveau qui est faux.
"""

import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld                        # noqa: E402
from analyse.noyau import run_agent, ExactOracle           # noqa: E402
from analyse.echelle import (clauses_depuis,               # noqa: E402
                             niveau_est_sur, niveau_est_fosse)

NIVEAUX = [0, 1, 2, 3]


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


def etat_de_connaissance(w, md, n):
    """(connues_sures, brise, pouvant_fosse) tels que l'agent les voit.

    `pouvant_fosse` = TOUTES les cellules sauf celles connues sans fosse.
    Une cellule sondee a distance (`cautious_probe`) n'a jamais ete entree :
    elle reste candidate a contenir une fosse, et doit donc faire partie de
    l'univers des contraintes -- pas seulement des cellules encore en file.
    """
    known_safe = set(w.visited) | {(0, 0)}
    brise = {c: (1 if "B" in w.observed[c] else 0) for c in w.observed}
    toutes = {(a, b) for a in range(n) for b in range(n)}
    pouvant = toutes - known_safe
    return known_safe, brise, pouvant


def collecter(n, nb_mondes):
    faits = []            # decide par l'enumeration, a son premier instant
    indet = []            # decides par personne (pour le controle soundness)
    vus = set()
    pour_niveau0 = 0

    for s in range(1, nb_mondes + 1):
        random.seed(s)
        ww = WumpusWorld(n=n)
        m = len(ww.pits)
        orc = ExactOracle(n=n, m=m, known_safe=((0, 0),))

        def pre_hook(it, w, md, orc=orc, s=s, n=n, m=m):
            nonlocal pour_niveau0
            if orc.n_consistent == 0 or not orc.contient(w.pits):
                return
            cells = [decode(k) for k in md if k != "A1"]
            if not cells:
                return
            poss = orc.possible_all(cells)
            forc = orc.forced_all(cells)
            known_safe, brise, undecided = etat_de_connaissance(w, md, n)
            u0, clauses = clauses_depuis(n, known_safe, brise, undecided)
            for c in cells:
                # verdicts EXACTS, sans comparaison flottante (voir
                # noyau.ExactOracle.forced_all)
                if c not in poss:
                    verdict = "SUR"
                elif c in forc:
                    verdict = "FOSSE"
                else:
                    # ATTENTION : une cellule indeterminee ici ne doit SURTOUT
                    # PAS etre marquee "vue" dans `vus` -- elle peut devenir
                    # decidee plus tard, et ce sont justement les faits les plus
                    # interessants. (C'etait le 3e bug de cette enquete : les
                    # premiers chiffres de ce script etaient biaisses a la
                    # baisse, et `exp11` l'a devoile en countant 2.5 fois plus
                    # de faits a taille egale.)
                    if len(indet) < 400:
                        indet.append((n, m, frozenset(known_safe),
                                      frozenset(brise.items()),
                                      frozenset(undecided), c, "INDET"))
                    continue
                if (s, c) in vus:
                    continue
                vus.add((s, c))
                faits.append((n, m, frozenset(known_safe),
                              frozenset(brise.items()),
                              frozenset(undecided), c, verdict))
                if verdict == "SUR" and c in u0:
                    pour_niveau0 += 1

        def hook(it, w, zone, md, mode, orc=orc):
            c = decode(zone)
            t = w.observed.get(c, "")
            orc.observe(c, 1 if "B" in t else 0)
            if mode == "sure" and zone != "A1":
                orc.forbid(c)

        run_agent(ww, hook=hook, pre_hook=pre_hook)
    return faits, indet, pour_niveau0


def niveau_min(fait, niveaux):
    n, m, ks, bi, und, c, verdict = fait
    brise = dict(bi)
    u0, clauses = clauses_depuis(n, set(ks), brise, set(und))
    for p in niveaux:
        ok = (niveau_est_sur(n, m, u0, clauses, set(und), c, p)
              if verdict == "SUR" else
              niveau_est_fosse(n, m, u0, clauses, set(und), c, p))
        if ok:
            return p
    return None


def main():
    for n, nb in [(3, 120), (4, 45)]:
        faits, indet, niv0 = collecter(n, nb)
        nsur = sum(1 for f in faits if f[6] == "SUR")
        print(f"=== n = {n} : {nb} mondes, {len(faits)} faits decides par "
              f"l'enumeration ({nsur} SUR, {len(faits)-nsur} FOSSE), "
              f"{len(indet)} cellules indeterminees ===")
        print(f"  (la regle du script voit deja {niv0} des {nsur} faits SUR)")

        # 1. distribution
        hist = {p: 0 for p in NIVEAUX}
        montee = []
        t0 = time.perf_counter()
        for f in faits:
            p = niveau_min(f, NIVEAUX)
            if p is None:
                montee.append(f)
            else:
                hist[p] += 1
        dt = time.perf_counter() - t0
        tot = max(1, len(faits))
        cum = 0
        print(f"  1) DISTRIBUTION (cout total {dt:.1f} s) :")
        for p in NIVEAUX:
            cum += hist[p]
            print(f"       niveau {p} : {hist[p]:4d} faits récupérés "
                  f"({100*hist[p]/tot:5.1f}%)   cumul {100*cum/tot:5.1f}%")
        print(f"       au-dela    : {len(montee):4d} faits "
              f"({100*len(montee)/tot:5.1f}%) à explorer plus profond")

        # 2. fermeture : jusqu'ou monter sur les faits durs
        if montee:
            print(f"  2) FERMETURE sur les {len(montee)} faits durs :")
            for p in [4, 5]:
                t0 = time.perf_counter()
                g = 0
                for f in montee:
                    if niveau_min([f][0], [p]) == p:
                        g += 1
                dt = time.perf_counter() - t0
                print(f"       niveau {p} : {g:4d}/{len(montee)} de plus   "
                      f"({dt:6.1f} s)")
        else:
            print("  2) FERMETURE : tout etait deja recupere")

        # 3. soundness : aucun niveau ne doit conclure sur l'indecidable
        viol = {p: {"SUR": 0, "FOSSE": 0} for p in [0, 1, 2]}
        for f in indet:
            n_, m_, ks, bi, und, c, _ = f
            brise = dict(bi)
            u0, clauses = clauses_depuis(n_, set(ks), brise, set(und))
            for p in viol:
                if niveau_est_sur(n_, m_, u0, clauses, set(und), c, p):
                    viol[p]["SUR"] += 1
                if niveau_est_fosse(n_, m_, u0, clauses, set(und), c, p):
                    viol[p]["FOSSE"] += 1
        print(f"  3) SOUNDNESS sur {len(indet)} cellules indeterminees "
              f"(doit etre 0) : " +
              ", ".join(f"niveau {p} : SUR={v['SUR']} FOSSE={v['FOSSE']}"
                        for p, v in viol.items()))
        print()


if __name__ == "__main__":
    main()
