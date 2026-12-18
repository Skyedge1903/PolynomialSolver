"""
analyse/exp6_lemme_verifie.py
=============================
EXPERIENCE 6 -- VERIFICATION MACHINE du lemme qui explique pourquoi
l'agent ne meurt JAMAIS (FATAL = 0 dans exp3 n'est pas un hasard).

Notations, pour une cellule i encore en course a la fin de l'iteration t :

    d_i = degre complet de i          = len(suiv(dico_zone, i))
    u_i = voisins encore en course    = len(suiv(ma_dimension, i))
    k_i = voisins TRAITES ayant percu la brise
    z_i = voisins TRAITES n'ayant PAS percu la brise

On a toujours d_i = k_i + z_i + u_i (un voisin est soit traite, soit en course).

LEMME (ce que l'experience doit confirmer) :
  (1) ZERO Justifie : chaque fois que l'algorithme ecrit ma_dimension[i][0] = 0,
      on a z_i >= 1.      Autrement dit : la remise a zero n'est jamais
      qu'une approximation, c'est LA regle d'infrence
      "pas de brise ici => tous mes voisins sont surs", deguisee en arithmetique.
  (2) ENTREE Justifiee : chaque fois que l'agent ENTRE en i, z_i >= 1.
  (3) idem pour la deuxieme coordonnee [1] avec les puanteurs ('S') et le wumpus.
  (4) CONTREUR : pour une cellule marquee mais jamais remise a zero,
      ma_dimension[i][0] == k_i / d_i exactement.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.wumpus2 import WumpusWorld                        # noqa: E402
from analyse.noyau import run_agent, neighbours_of         # noqa: E402


def decode(lab):
    return ord(lab[:1]) - ord('A'), ord(lab[1:]) - ord('1')


def label_of(cell):
    return chr(cell[0] + ord('A')) + chr(cell[1] + ord('1'))


def decompte(n, ww, md, lab, letter):
    """k, z, u, d selon que letter='B' (brise/fosse) ou 'S' (puanteur/wumpus)."""
    c = decode(lab)
    vois = neighbours_of(n, c)
    u = sum(1 for v in vois if label_of(v) in md)
    k = z = 0
    for v in vois:
        if label_of(v) in md:
            continue
        t = ww.observed.get(v)
        if t is None:
            continue
        if letter in t:
            k += 1
        else:
            z += 1
    return k, z, u, len(vois)


def main(n=4, n_mondes=800):
    res = dict(zerages=0, zerages_justes=0, zerages_justes_S=0, zerages_S=0,
               zerages_S_par_W=0,
               entrees=0, entrees_justes=0, entrees_justes_S=0,
               compteurs=0, compteurs_ok=0, exceptions=[])

    for s in range(1, n_mondes + 1):
        random.seed(s)
        ww = WumpusWorld(n=n)
        prev = [{}]
        decision = [{}]
        zeroed = [set()]      # cellules deja remises a zero au moins une fois

        def pre_hook(it, w, md):
            decision[0] = {k: list(v) for k, v in md.items()}

        def hook(it, w, zone, md, mode):
            if mode == "sure" and zone != "A1":
                res["entrees"] += 1
                k, z, u, d = decompte(n, w, md, zone, 'B')
                if z >= 1:
                    res["entrees_justes"] += 1
                else:
                    res["exceptions"].append(("ENTREE SANS JUSTIFICATION",
                                              s, it, zone, k, z, u, d))
                k, z, u, d = decompte(n, w, md, zone, 'S')
                if z >= 1:
                    res["entrees_justes_S"] += 1

        def iter_hook(it, w, md):
            for lab, v in md.items():
                if lab == "A1":
                    continue
                if lab not in prev[0]:
                    continue
                av0, av1 = prev[0][lab][0], prev[0][lab][1]
                # (1) remises a zero de la coordonnee brise
                if av0 > 0.0 and v[0] == 0.0:
                    res["zerages"] += 1
                    zeroed[0].add(lab)
                    k, z, u, d = decompte(n, w, md, lab, 'B')
                    if z >= 1:
                        res["zerages_justes"] += 1
                    else:
                        res["exceptions"].append(("ZERO SANS JUSTIFICATION",
                                                  s, it, lab, k, z, u, d))
                if av1 > 0.0 and v[1] == 0.0:
                    res["zerages_S"] += 1
                    k, z, u, d = decompte(n, w, md, lab, 'S')
                    if z >= 1:
                        res["zerages_justes_S"] += 1
                    elif any("W" in t for t in w.observed.values()):
                        # l'autre source de remise a zero de la puanteur :
                        # la branche 'W' (ligne 54-58) which zeroes GLOBALLY
                        # all stench values once the wumpus is dead. Sound:
                        # a dead wumpus stinks nowhere.
                        res["zerages_S_par_W"] += 1
                    else:
                        res["exceptions"].append(("ZERO_S SANS JUSTIFICATION",
                                                  s, it, lab, k, z, u, d))
                # (4) lecture compteur : seulement si JAMAIS remise a zero
                if (v[2] == "Modifie" and v[0] > 0.0 and lab not in zeroed[0]):
                    res["compteurs"] += 1
                    k, z, u, d = decompte(n, w, md, lab, 'B')
                    if abs(v[0] - k / d) < 1e-9:
                        res["compteurs_ok"] += 1
                    else:
                        res["exceptions"].append(("COMPTEUR != k/d",
                                                  s, it, lab, v[0], k, d))
            prev[0] = {k: list(v) for k, v in md.items()}

        run_agent(ww, hook=hook, pre_hook=pre_hook, iter_hook=iter_hook)

    print(f"=== n = {n}, {n_mondes} mondes ===")
    print(f" (1) remises a zero de la coordonnee brise  : {res['zerages']}")
    print(f"     dont justifiees par z>=1 (sans brise)  : {res['zerages_justes']}")
    print(f" (1S) remises a zero de la coordonnee puant : {res['zerages_S']}")
    print(f"     dont justifiees par z>=1 (sans puant.) : {res['zerages_justes_S']}")
    print(f"     dont justifiees par wumpus tue ('W')   : {res['zerages_S_par_W']}")
    print(f" (2) entrees de l'agent                     : {res['entrees']}")
    print(f"     dont justifiees par z>=1               : {res['entrees_justes']}")
    print(f"     (coordonnee puanteur)                  : {res['entrees_justes_S']}")
    print(f" (4) lecture 'compteur normalise' p=k/d     : "
          f"{res['compteurs_ok']}/{res['compteurs']} exactes")
    print(f" EXCEPTIONS : {len(res['exceptions'])}")
    for e in res["exceptions"][:10]:
        print("   ", e)


if __name__ == "__main__":
    main()
