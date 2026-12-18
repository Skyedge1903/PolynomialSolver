"""
analyse/noyau.py
================
Noyau d'analyse de Dev_wumpus.py.

Contient :
  1. suiv() et convert() : recopies VERBATIM depuis Dev_wumpus.py
  2. run_agent()         : replica FIDELE de la boucle de Dev_wumpus.py,
                           instrumentee (compteurs + hook d'observation)
  3. un etalon-or : ce que signifierait une INFERENCE EXACTE sur le meme
                     monde, calcule par enumeration complete.

Conventions : une cellule est un couple (x, y) = (indice de lettre, indice de
chiffre), comme le produit convert("A1") = (0, 0).
"""

import itertools
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ORTH = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ----------------------------------------------------------------------
# 1. Recopie verbatim des deux fonctions utilitaires de Dev_wumpus.py
# ----------------------------------------------------------------------

def suiv(dico, string):
    """Voisins ORTHOGONAUX de `string` qui sont encore dans `dico`.
    (code de Dev_wumpus.py lignes 4-11, sans changement)"""
    l1 = []
    for i in ([-1, 1]):
        w = chr(ord(string[:1]) + i) + string[1:]
        b = string[:1] + chr(ord(string[1:]) + i)
        l1.append(w) if w in dico else l1
        l1.append(b) if b in dico else l1
    return l1


def convert(string):
    """(ligne, colonne) depuis une etiquette 'A1'. UN CHIFFRE seulement.
    (code de Dev_wumpus.py lignes 14-15, sans changement)"""
    return ord(string[:1]) - ord('A'), ord(string[1:]) - ord('1')


def label(x, y):
    return chr(x + ord('A')) + chr(y + ord('1'))


def neighbours_of(n, cell):
    x, y = cell
    return [(x + dx, y + dy) for dx, dy in ORTH
            if 0 <= x + dx < n and 0 <= y + dy < n]


def degree(n, cell):
    return len(neighbours_of(n, cell))


# ----------------------------------------------------------------------
# 2. Replica fidele de la boucle de Dev_wumpus.py
# ----------------------------------------------------------------------

def run_agent(ww, hook=None, pre_hook=None, iter_hook=None):
    """Copie conforme de Dev_wumpus.py lignes 20-59 + 61-78.

    pre_hook(iteration, ww, ma_dimension) : appele APRES le tri, AVANT
        l'appel a l'oracle -> c'est le veritable instant de decision.
    hook(iteration, ww, zone, ma_dimension, mode) : appele apres l'oracle.
    iter_hook(iteration, ww, ma_dimension) : appele en FIN d'iteration,
        apres la boucle de decroissance -> permet de voir les remises a zero.

    Retourne un dict de statistiques.
    """
    stats = {"iterations": 0, "probes": 0, "cautious": 0, "percepts": 0,
             "suiv_calls": 0, "deaths": 0}

    taille_jeu = ww.get_n()
    dico_zone = {chr(i + ord('A')) + chr(j + ord('1'))
                 for i in range(taille_jeu) for j in range(taille_jeu)}
    ma_dimension = {
        chr(i + ord('A')) + chr(j + ord('1')):
            [0.0, 0.0, "Original", "Original"] if j == 0 and i == 0
            else [0.25, 1 / 16, "Original", "Original"]
        for i in range(taille_jeu) for j in range(taille_jeu)}
    wumpus_catch = False

    n0 = len(ma_dimension)
    while len(ma_dimension) > 0:
        ma_dimension = dict(sorted(ma_dimension.items(),
                                   key=lambda x: max(x[1][0], x[1][1])))

        if pre_hook is not None:
            pre_hook(stats["iterations"], ww, ma_dimension)

        zone = list(ma_dimension.keys())[0]
        mode = "sure"
        if ma_dimension[zone][0] == 0.0 and ma_dimension[zone][1] == 0.0:
            if ma_dimension[zone][2] == "Original" and ma_dimension[zone][3] == "Original":
                type_zone = (ww.get_percepts())[2]
                stats["percepts"] += 1
            else:
                type_zone = (ww.probe(convert(zone)[0], convert(zone)[1]))[1]
                stats["probes"] += 1
        else:
            zone = list(ma_dimension.keys())[len(ma_dimension) - 1]
            type_zone = (ww.cautious_probe(convert(zone)[0], convert(zone)[1]))[1]
            stats["cautious"] += 1
            mode = "prudent"

        if 'B' in type_zone:
            for i in suiv(ma_dimension, zone):
                stats["suiv_calls"] += 1
                if ma_dimension[i][2] == "Original":
                    ma_dimension[i][0] = 1.0 / len(suiv(dico_zone, i))
                    ma_dimension[i][2] = "Modifie"
                else:
                    ma_dimension[i][0] = ma_dimension[i][0] + (1.0 / len(suiv(dico_zone, i)))
        if 'S' in type_zone:
            if not wumpus_catch:
                for i in suiv(ma_dimension, zone):
                    stats["suiv_calls"] += 1
                    if ma_dimension[i][3] == "Original":
                        ma_dimension[i][1] = 1.0 / len(suiv(dico_zone, i))
                        ma_dimension[i][3] = "Modifie"
                    else:
                        ma_dimension[i][1] = ma_dimension[i][1] + (1.0 / len(suiv(dico_zone, i)))
        if 'W' in type_zone:
            for i in ma_dimension:
                ma_dimension[i][1] = 0.0
                ma_dimension[i][3] = "Modifie"
            wumpus_catch = True

        if hook is not None:
            hook(stats["iterations"], ww, zone, ma_dimension, mode)

        del ma_dimension[zone]

        for i in suiv(ma_dimension, zone):
            stats["suiv_calls"] += 1
            if ma_dimension[i][0] != 0.0:
                if ma_dimension[i][2] == "Original":
                    if ma_dimension[i][0] - 0.25 + len((suiv(ma_dimension, i))) * 1 / len(suiv(dico_zone, i)) < 1:
                        stats["suiv_calls"] += 1
                        ma_dimension[i][0] = 0.0
                        ma_dimension[i][2] = "Modifie"
                else:
                    if ma_dimension[i][0] + len((suiv(ma_dimension, i))) * 1 / len(suiv(dico_zone, i)) < 1:
                        stats["suiv_calls"] += 1
                        ma_dimension[i][0] = 0.0

            if ma_dimension[i][1] != 0.0:
                if ma_dimension[i][3] == "Original":
                    if ma_dimension[i][1] - (1 / 16) + len((suiv(ma_dimension, i))) * 1 / len(suiv(dico_zone, i)) < 1:
                        stats["suiv_calls"] += 1
                        ma_dimension[i][1] = 0.0
                        ma_dimension[i][3] = "Modifie"
                else:
                    if ma_dimension[i][1] + len((suiv(ma_dimension, i))) * 1 / len(suiv(dico_zone, i)) < 1:
                        stats["suiv_calls"] += 1
                        ma_dimension[i][1] = 0.0

        stats["iterations"] += 1

        if iter_hook is not None:
            iter_hook(stats["iterations"], ww, ma_dimension)

    stats["n_initial"] = n0
    stats["cost"] = ww.get_cost()
    stats["dead"] = getattr(ww, "dead", False)
    return stats


# ----------------------------------------------------------------------
# 3. L'etalon-or : l'inference logique EXACTE sur les memes percepts
# ----------------------------------------------------------------------

def observations(ww):
    """Etat de connaissance de l'agent, sous la forme la plus utile :
    liste des cellules ENTREES avec leur valeur de brise, ensemble des
    cellules connues sans fosse (les entrees), fosse = cellule du wumpus
    connue si 'W' percu."""
    obs = {}
    for cell in getattr(ww, "visited", set()):
        t = ww.observed[cell]
        obs[cell] = 1 if "B" in t else 0
    return obs


def possible_pit_uncounted(n, obs, entered, x):
    """Cas SANS contrainte de nombre global de fosses.

    Une configuration est une fonction pits : cellules -> {0,1}.
    Contraintes : b(c)=0 => aucun puits dans N(c) ; b(c)=1 => au moins un.
    Monotone vers le haut : on peut simply tout mettre a 1 sauf l'ensemble
    force a 0. Donc decidable en temps LINEAIRE.

    Renvoie True si une configuration coherente met une fosse en x."""
    if x in entered:
        return False
    force_zero = set()
    for c, b in obs.items():
        if b == 0:
            force_zero |= set(neighbours_of(n, c))
    if x in force_zero:
        return False                          # x est prouve sans fosse
    # toutes les contraintes b=1 doivent pouvoir etre satisfaites ailleurs
    for c, b in obs.items():
        if b == 1:
            cand = [v for v in neighbours_of(n, c)
                    if v not in force_zero and v not in entered]
            if not cand:
                return False                  # percept impossible : incoherence
    return True


def configs_consistentes(n, obs, entered, m, x_forced=None):
    """Enumere les placements de EXACTEMENT m fosses coherents avec les
    percepts. C'est la qui est l'exponentielle."""
    cands = [c for c in ((x, y) for x in range(n) for y in range(n))
             if c not in entered]
    if x_forced is not None:
        if x_forced not in cands:
            return 0, 0
        others = [c for c in cands if c != x_forced]
        if m < 1:
            return 0, 0
        chosen_iter = ((x_forced,) + rest for rest in
                       itertools.combinations(others, m - 1))
    else:
        chosen_iter = itertools.combinations(cands, m)

    tot = 0
    for cfg in chosen_iter:
        s = set(cfg)
        ok = True
        for c, b in obs.items():
            hit = any(v in s for v in neighbours_of(n, c))
            if hit != (b == 1):
                ok = False
                break
        if ok:
            tot += 1
    return tot


def possible_pit_counted(n, obs, entered, m, x):
    """Avec contrainte de cardinalite globale (m fosses au total) :
    x peut-il contenir une fosse ?  -- force brute, donc exponentielle."""
    return configs_consistentes(n, obs, entered, m, x_forced=x) > 0


def posterior_pit(n, obs, entered, m, x):
    """P(x est une fosse | percepts), prior equiprobable sur les placements
    de exactement m fosses. Force brute."""
    with_x = configs_consistentes(n, obs, entered, m, x_forced=x)
    total = configs_consistentes(n, obs, entered, m)
    if total == 0:
        return None
    return with_x / total


def exact_oracle(n, obs, entered, m, cells):
    """Un seul passage en force brute -> P(fosse en x) pour TOUTES les x.

    C'est l'etalon-or : la vraie distribution a posteriori bayesienne,
    conditionnee sur exactement ce que l'agent sait (brises des cellules
    observees, et cellules connues sans fosse = celles ENTREES).

    Coute C(N, m) enumerations : exponentiel en n**2. C'est le prix de
    l'EXACTITUDE."""
    cands = [c for c in ((a, b) for a in range(n) for b in range(n))
             if c not in entered]
    tot = 0
    cnt = {c: 0 for c in cells}
    for cfg in itertools.combinations(cands, m):
        s = set(cfg)
        ok = True
        for c, b in obs.items():
            hit = any(v in s for v in neighbours_of(n, c))
            if hit != (b == 1):
                ok = False
                break
        if not ok:
            continue
        tot += 1
        for c in cells:
            if c in s:
                cnt[c] += 1
    if tot == 0:
        return None
    return {c: cnt[c] / tot for c in cells}


def possible_uncounted(n, obs, entered):
    """Cas SANS contrainte de cardinalite : ensemble des cellules ou une
    fosse est logiquement possible. Lineaire (voir possible_pit_uncounted)."""
    force_zero = set()
    for c, b in obs.items():
        if b == 0:
            force_zero |= set(neighbours_of(n, c))
    return {c for c in ((a, b) for a in range(n) for b in range(n))
            if c not in entered and c not in force_zero}


class ExactOracle:
    """Etalon-or INCREMENTAL.

    Enumere une fois pour toutes les C(N-1, m) placements de m fosses, puis
    FILTRE cette liste a chaque percept. Comme le filtre est monotone, le
    cout total par monde reste ~ C(N-1, m) * n**2, au lieu de le repayer a
    chaque etape.

    Rend la verite bayesienne exacte, ce qui permet de mesurer l'ecart
    avec ce que calcule Dev_wumpus.py.
    """

    def __init__(self, n, m, known_safe=((0, 0),)):
        cells = [(a, b) for a in range(n) for b in range(n)]
        cands = [c for c in cells if c not in set(known_safe)]
        self.n = n
        self._nb = {c: tuple(neighbours_of(n, c)) for c in cells}
        self.configs = [frozenset(cfg) for cfg in
                        itertools.combinations(cands, m)
                        if not (set(cfg) & set(known_safe))]
        self._jeu = set(self.configs)
        self.n_initial = len(self.configs)

    def contient(self, cfg):
        """Auto-controle : la VERITE du monde doit rester dans la liste."""
        return frozenset(cfg) in self._jeu

    def observe(self, cell, breeze):
        """Percept : en `cell`, il y a de la brise ssi une fosse est voisine."""
        want = (breeze == 1)
        nb = self._nb[cell]
        self.configs = [cfg for cfg in self.configs
                        if any(v in cfg for v in nb) == want]
        self._jeu = set(self.configs)

    def forbid(self, cell):
        """La cellule est connue SANS fosse (l'agent y est entre vivant)."""
        self.configs = [cfg for cfg in self.configs if cell not in cfg]
        self._jeu = set(self.configs)

    @property
    def n_consistent(self):
        return len(self.configs)

    def posterior(self, cell):
        if not self.configs:
            return None
        return sum(1 for cfg in self.configs if cell in cfg) / len(self.configs)

    def posterior_all(self, cells):
        """Un seul passage sur les configurations -> posterieurs de toutes
        les cellules. Indispensable pour que l'experience tienne en temps."""
        out = {c: 0.0 for c in cells}
        if not self.configs:
            return out
        inv = 1.0 / len(self.configs)
        for cfg in self.configs:
            for c in cells:
                if c in cfg:
                    out[c] += inv
        return out

    def possible_all(self, cells):
        """Cells : une fosse y est logiquement possible. Un seul passage."""
        seen = set()
        for cfg in self.configs:
            seen |= cfg
        return set(cells) & seen

    def forced_all(self, cells):
        """Cells ou TOUTES les configurations mettent une fosse.

        Exact, par intersection d'ensembles. A TOUJOURS utiliser de preference
        a `posterior_all(...) == 1.0` : la somme de N termes 1/N ne vaut pas
        exactement 1.0 en flottant, et ce test faux a produit quinze fausses
        violations de soundness dans cette enquete.
        """
        if not self.configs:
            return set()
        commun = set(self.configs[0])
        for cfg in self.configs[1:]:
            commun &= cfg
            if not commun:
                break
        return set(cells) & commun

    def possible(self, cell):
        """Une fosse en `cell` est-elle LOGIQUEMENT POSSIBLE ?"""
        return any(cell in cfg for cfg in self.configs)

    def provably_safe(self, cell):
        """Toutes les configurations coherentes mettent `cell` sans fosse ?"""
        return self.configs and not any(cell in cfg for cfg in self.configs)
