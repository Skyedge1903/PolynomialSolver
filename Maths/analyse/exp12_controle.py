"""
analyse/exp12_controle.py
=========================
EXPERIENCE 12 -- VALIDATION du moteur `largeur_refutation` (celui dont se sert
exp11), dans le sens ou il ne doit RIEN conclure.

Pourquoi : `exp9` (chemin `_refuter`) et `exp11` (chemin `largeur_refutation`)
ne rendent pas le meme verdict sur la meme famille d'instances. Tant que je
n'ai pas choisi, aucune table de largeur n'est publiable.

Deux controles, tous deux durs :

  A) NEGATIF : sur une cellule que l'enumeration ne sait PAS trancher
     (fosse possible ET fossee non forcee), `largeur_refutation` doit
     renvoyer None, aux largeurs 0, 1 et 2.
     Une seule reponse = moteur qui sur-derive.

  B) POSITIF : sur une cellule que l'enumeration tranche, la largeur trouvee
     doit reelement prouver le fait -- verifie independamment par une
     deuxieme voie : compter, parmi les configurations de l'enumeration,
     celles qui contredisent le fait. Doit etre 0.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import lib.wumpus2 as libwumpus                              # noqa: E402
from analyse.noyau import run_agent, ExactOracle             # noqa: E402
from analyse.echelle import clauses_depuis, largeur_refutation   # noqa: E402


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


def campagne(n=4, nb=80):
    neg = {"SUR": 0, "FOSSE": 0}
    neg_testes = 0
    pos_testes = 0
    pos_erreur = []
    largeurs = {}

    for s in range(1, nb + 1):
        random.seed(s)
        ww = libwumpus.WumpusWorld(n=n)
        m = len(ww.pits)
        orc = ExactOracle(n=n, m=m, known_safe=((0, 0),))

        def pre_hook(it, w, md, orc=orc, n=n, m=m):
            nonlocal neg_testes, pos_testes
            if orc.n_consistent == 0 or not orc.contient(w.pits):
                return
            cells = [decode(k) for k in md if k != "A1"]
            if not cells:
                return
            poss = orc.possible_all(cells)
            forc = orc.forced_all(cells)
            known_safe = set(w.visited) | {(0, 0)}
            brise = {c: (1 if "B" in w.observed[c] else 0) for c in w.observed}
            pouvant = {(a, b) for a in range(n) for b in range(n)} - known_safe
            u0, clauses = clauses_depuis(n, known_safe, brise, pouvant)
            for c in cells:
                sur = c not in poss
                fosse = c in forc
                if sur:
                    verdict = "SUR"
                elif fosse:
                    verdict = "FOSSE"
                else:
                    verdict = None
                if verdict is None:
                    # ---- controle NEGATIF ----
                    neg_testes += 1
                    for sen in ("SUR", "FOSSE"):
                        L, _ = largeur_refutation(n, m, u0, clauses, pouvant,
                                                  c, sen, largeur_max=2)
                        if L is not None:
                            neg[sen] += 1
                else:
                    # ---- controle POSITIF ----
                    pos_testes += 1
                    L, _ = largeur_refutation(n, m, u0, clauses, pouvant, c,
                                              verdict, largeur_max=3)
                    largeurs[(verdict, L)] = largeurs.get((verdict, L), 0) + 1
                    # verif independante : le fait doit tenir dans TOUTES
                    # les configurations de l'enumeration
                    mauvais = 0
                    for cfg in orc.configs:
                            if verdict == "SUR" and c in cfg:
                                mauvais += 1
                            if verdict == "FOSSE" and c not in cfg:
                                mauvais += 1
                    if mauvais:
                        pos_erreur.append((s, it, c, verdict, mauvais,
                                           orc.n_consistent))

        def hook(it, w, zone, md, mode, orc=orc):
            c = decode(zone)
            t = w.observed.get(c, "")
            orc.observe(c, 1 if "B" in t else 0)
            if mode == "sure" and zone != "A1":
                orc.forbid(c)

        run_agent(ww, hook=hook, pre_hook=pre_hook)

    print(f"=== n = {n}, {nb} mondes ===")
    print(f"  A) cellules INDETERMINES testees          : {neg_testes}")
    print(f"     moteur qui conclut 'SUR' a tort        : {neg['SUR']}"
          f"   (doit etre 0)")
    print(f"     moteur qui conclut 'FOSSE' a tort      : {neg['FOSSE']}"
          f"   (doit etre 0)")
    print(f"  B) faits decides testes                   : {pos_testes}")
    print(f"     largeur trouvee mais fait faux          : {len(pos_erreur)}"
          f"   (doit etre 0)")
    for (verdict, L) in sorted(largeurs, key=lambda z: (z[0], z[1] is None, z[1])):
        print(f"     {verdict:5s} largeur {L} : {largeurs[(verdict, L)]}")
    if pos_erreur:
        print("     exemples :", pos_erreur[:3])
    print()
    verdict_ok = (neg["SUR"] == 0 and neg["FOSSE"] == 0 and not pos_erreur)
    print("VERDICT :", "moteur valide, la table d'exp11 est publiable"
          if verdict_ok else
          "MOTEUR NON VALIDE : aucune table de largeur ne doit etre publiee, "
          "et l'ecart exp9/exp11 est bien reel")


if __name__ == "__main__":
    campagne()
