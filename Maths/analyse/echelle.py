"""
analyse/echelle.py
==================
L'echelle du raisonnement LOCAL vers le raisonnement GLOBAL.

Donnees d'entree d'un etat de connaissance (ce que l'agent a vecu) :

    n, m          : taille du plateau, nombre total de fosses (connu : 0.25 n^2)
    known_safe    : cellules connues sans fosse (celles ENTREEES + A1)
    brise         : {cellule observee : 0 ou 1}  (brise percue ou non)
                    - observee = entree OU seulement sondee par l'oracle
    undecided     : cellules pouvant encore contenir une fosse

De ces donnees on tire le reseau de contraintes :

    B(c) = 0  ->  pour tout v in N(c) : NOT X_v        (clauses unitaires)
    B(c) = 1  ->  OR( X_v ) pour v in N(c) \\ known_safe (clause de taille <=4)
    global    :  somme X_v = m                        (contrainte de comptage)

NIVEAUX (definition precise, monotone, terminant a l'exactitude) :

  niveau 0  REGLE DU SCRIPT.  x est declare sur si un voisin observe a percu
            "pas de brise". C'est exactement le contenu du lemme 2 de
            `theoreme.md`. Lineaire.
  niveau 1  PROPAGATION UNITAIRE (le moteur de tout solveur SAT).
            + clause de brise reduite a un seul candidat -> fosse FORCEE ;
            + une fosse forcee satisfait les clauses qui la contiennent ;
            + comptage : m fosses forcees -> tout le reste est sur ;
              impossible d'atteindre m -> contradiction.
  niveau p  LOOKAHEAD a p-1 branchements.  On suppose "x est une fosse", on
            essaie TOUTES les affectations d'au plus p-1 autres cellules, on
            propage a chaque branche. Si aucune branche ne survit, x est sur.
            Cout ~ C(N, p-1) * 2^(p-1) : c'est le barreau qui explose.

Au niveau N (N = |undecided|), c'est l'enumeration complete : exact par
definition. L'echelle est donc un chemin explicite du polynomial (0, 1) a
l'exponentiel (N), et on peut mesurer ou se situent les faits reels.
"""

import itertools


def clauses_depuis(n, known_safe, brise, undecided):
    """Construit (unitaires, clauses_de_brise) depuis l'etat de connaissance.

    `undecided` DOIT etre l'ensemble des cellules POUVANT ENCORE CONTENIR UNE
    FOSSE, c'est-a-dire toutes les cellules sauf celles connues sans fosse.
    Attention : une cellule seulement SONDEE (cautious_probe) n'a jamais ete
    entree ; elle peut donc encore contenir une fosse, et doit rester dans
    l'univers. (Premiere version de ce module : elle en etait absente, ce qui
    faussait tout le reseau de contraintes.)

    Une clause de brise sans aucun candidat est une CONTRADICTION (une brise
    sans aucune fosse possible autour) : elle est renvoyee comme clause vide,
    surtout pas jetee. (C'etait le deuxieme bug.)
    """
    unitaires = set(known_safe)
    clauses = []
    for c, b in brise.items():
        nb = [v for v in neighbours(n, c) if v in undecided]
        if b == 0:
            unitaires |= set(nb)              # personne autour de c
        else:
            clauses.append(frozenset(v for v in nb if v not in unitaires))
    return unitaires, clauses


def neighbours(n, cell):
    x, y = cell
    return [(a, b) for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
            if 0 <= a < n and 0 <= b < n]


def propager(n, m, safe, pit, clauses, undecided):
    """Fermeture par propagation unitaire + comptage.

    Renvoie (safe, pit) ou None si contradiction atteinte.
    Point delicat (piege classique) : une clause dont un candidat est une
    fosse forcee est SATISFAITE, donc on la RETIRE -- ce n'est surtout pas
    une clause vide donc une contradiction.
    """
    safe, pit = set(safe), set(pit)
    undecided = set(undecided)
    clauses = [frozenset(c) for c in clauses]
    while True:
        if safe & pit:
            return None
        if len(pit) > m:
            return None
        libres = undecided - safe - pit
        if len(pit) + len(libres) < m:
            return None                       # on ne pourra jamais atteindre m
        if len(pit) == m and libres:
            safe |= libres                    # comptage sature : tout le reste sur
            libres = set()
        nouvelles = set()
        nouvelles_pits = set()
        surv = []
        for cl in clauses:
            vivantes = cl - pit               # satisfaite par une fosse forcee ?
            if vivantes != cl:
                continue                      # oui -> clause retiree
            cands = vivantes - safe
            if not cands:
                return None                   # brise sans explication : contradictoire
            if len(cands) == 1:
                v = next(iter(cands))
                if v not in pit:
                    nouvelles_pits.add(v)
            surv.append(cands)
        if not nouvelles_pits and not (nouvelles):
            break
        pit |= nouvelles_pits
        clauses = surv
        undecided = libres
    return safe, pit


def _refuter(n, m, safe, clauses, undecided, hypo_pit, hypo_safe, profondeur):
    """L'hypothese est-elle refutees en explorant au plus `profondeur` cellules ?

    Critere CORRECT (et monotone) : il EXISTE un ensemble S de <= profondeur
    cellules telles que TOUTES les affectations de S, combinees a l'hypothese,
    menent a contradiction par propagation.

    Le piege, dans lequel je suis tombe a la premiere ecriture : si on exige
    "toutes les affectations de TOUTES les tailles <= profondeur contredisent",
    la taille 0 (aucun branchement) suffit a faire echouer le test, et
    brancher ne peut plus rien apporter. Le branchement n'aide que s'il est
    EXISTENTIEL : il faut exister les BONNES k cellules a explorer.

    profondeur = 0 : propagation seche (l'hypothese seule se refute).
    profondeur = N : exploration complete = l'enumeration.
    """
    autres = [v for v in undecided if v not in hypo_pit and v not in hypo_safe]
    for k in range(0, min(profondeur, len(autres)) + 1):
        toutes_contredisent = True
        for combo in itertools.combinations(autres, k):
            for mask in range(2 ** k):
                s = set(safe) | set(hypo_safe)
                p = set(hypo_pit)
                conflit = False
                for i, v in enumerate(combo):
                    if (mask >> i) & 1:
                        if v in s:
                            conflit = True
                            break
                        p.add(v)
                    else:
                        if v in p:
                            conflit = True
                            break
                        s.add(v)
                if not conflit and propager(n, m, s, p, clauses,
                                            undecided) is not None:
                    toutes_contredisent = False
                    break
            if not toutes_contredisent:
                break
        if toutes_contredisent:
            return True          # refute avec ce jeu de k explorations
    return False


def largeur_refutation(n, m, safe, clauses, undecided, x, verdict,
                       largeur_max=None, k_seul=None):
    """PLUS PETITE largeur (nombre de cellules explorees) qui prouve le fait.

    largeur 0 : la propagation seche refute l'hypothese contraire.
    largeur L : il existe un jeu de L cellules dont TOUTES les 2^L affectations
                menent a contradiction.
    largeur = |autres| : analyse de cas complete = l'enumeration. Si le fait est
                reellement decide, cette largeur doit suffire : c'est un
                auto-controle tres fort de tout le module.

    Renvoie (largeur, nombre_de_propagations).
    """
    autres = [v for v in undecided if v != x]
    if largeur_max is None:
        largeur_max = len(autres)
    cotes = ([k_seul] if k_seul is not None
             else range(0, min(largeur_max, len(autres)) + 1))
    calls = 0
    for k in cotes:
        for combo in itertools.combinations(autres, k):
            refute = True
            for mask in range(2 ** k):
                s, p = set(safe), set()
                if verdict == "SUR":
                    p.add(x)                      # on refute "x est une fosse"
                else:
                    s.add(x)                      # on refute "x est sure"
                ok = True
                for i, v in enumerate(combo):
                    if (mask >> i) & 1:
                        if v in s:
                            ok = False
                            break
                        p.add(v)
                    else:
                        if v in p:
                            ok = False
                            break
                        s.add(v)
                if not ok:
                    continue                      # branche absurde d'office
                calls += 1
                # propager renvoie None si la branche est CONTRADICTOIRE.
                # (Je l'avais inverse : c'est exactement ce que le controle de
                #  fermeture est la pour attraper.)
                if propager(n, m, s, p, clauses, undecided) is None:
                    continue                      # contradiction : cette branche ne sauve rien
                refute = False                    # une branche coherentee survit
                break
            if refute:
                return k, calls
    return None, calls


def niveau_est_sur(n, m, safe, clauses, undecided, x, profondeur):
    """`x` est-elle prouvee SURE au niveau `profondeur` ?"""
    if profondeur == 0:
        return x in safe                        # regle du script : unitaires seules
    if x not in undecided:
        return x in safe
    # prouver "sur" = refuter "x est une fosse"
    return _refuter(n, m, safe, clauses, undecided, {x}, set(), profondeur - 1)


def niveau_est_fosse(n, m, safe, clauses, undecided, x, profondeur):
    """`x` est-elle prouvee FOSSE au niveau `profondeur` ?"""
    if profondeur == 0:
        return False       # la regle du script ne prouve JAMAIS une fosse
    if x not in undecided:
        return False
    # prouver "fosse" = refuter "x est sure"
    return _refuter(n, m, safe, clauses, undecided, set(), {x}, profondeur - 1)
