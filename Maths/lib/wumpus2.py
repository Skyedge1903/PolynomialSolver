"""
lib/wumpus2.py  --  RECONSTRUCTION HONNETE (par moi, 2026-12-08)
================================================================

Le fichier original `lib/wumpus2.py` appele par Dev_wumpus.py n'existe plus
nulle part sur cette machine (verifie : Desktop, Documents, Downloads,
recherche `*umpus*`). Cette reconstruction sert a rendre Dev_wumpus.py
EXECUTABLE et a mesurer ou vit la complexite reelle.

API exigee par Dev_wumpus.py (dictee par le script, pas par moi) :
    WumpusWorld()                constructeur SANS argument -> taille figee
    ww.get_n()                  -> taille du cote du plateau
    ww.get_percepts()           -> tuple, [2] = chaine de percept (position courante)
    ww.probe(x, y)              -> tuple, [1] = chaine de type de la cellule (x,y)
    ww.cautious_probe(x, y)     -> tuple, [1] = chaine de type, SANS entrer
    ww.get_cost()               -> Reel
    ww.get_knowledge()          -> dict

Indices archeologiques qui contraignent la reconstruction :
  * Dev_wumpus.py ligne 23 initialise les prior a [0.25, 1/16].
      0.25  = densite de fosses classique (AIMA : 10 % ou 25 %)
      1/16  = 1/4**2 = P(le wumpus est dans cette cellule) pour un plateau 4x4
    -> le constructeur par defaut est donc quasi-certainement n = 4.
  * Dev_wumpus.py ligne 15 : `ord(string[1:]) - ord('1')` ne decode qu'UN
    seul caractere de colonne -> le script est INCOMPATIBLE avec n >= 10.
    (idem ligne 8 : `chr(ord(string[1:]) + i)`)
  * Les lettres de type utilisees par le script : 'B' (brise), 'S' (puanteur),
    'W' (wumpus tue). 'P' (fosse) n'est JAMAIS testee -> le script ne
    detecte pas la mort de l'agent.

Choix documentes (aucun n'affecte l'analyse de complexite) :
  * probe(x,y) : deplacement en ligne Manhattan (teleportation) vers (x,y),
    le danger de la DESTINATION s'applique, cout += distance Manhattan.
  * cautious_probe(x,y) : observation a distance (fleche), ne tue jamais
    l'agent, mais revele le meme type de cellule. cout += 1.
  * entree dans une fosse : mort, cout += DEATH, le monde est fige.
  * entree dans la cellule du wumpus : le tue ('W'), desinfecte les puanteurs.
"""

import random

MOVE_COST = 1.0
ARROW_COST = 1.0
DEATH_COST = 1000.0

ORTH = ((1, 0), (-1, 0), (0, 1), (0, -1))


class WumpusWorld:
    def __init__(self, n=4, pit_density=0.25, seed=None):
        self.n = n
        self.rng = random.Random(seed) if seed is not None else random
        self.cost = 0.0
        self.dead = False
        self.wumpus_alive = True
        self.observed = {}          # (x,y) -> chaine de type revelee
        self.visited = set()        # cellules REELLEMENT entrees (agent vivant)
        self.peeked = set()         # cellules seulement observees a distance
        self.pos = (0, 0)           # A1

        cells = [(i, j) for i in range(n) for j in range(n)]
        # A1 est sur de dans la definition classique du probleme.
        candidates = [c for c in cells if c != (0, 0)]
        m = int(round(pit_density * n * n))
        m = max(0, min(m, len(candidates) - 1))     # -1 : reserve au wumpus
        self.pits = set(self.rng.sample(candidates, m))
        free = [c for c in candidates if c not in self.pits]
        self.wumpus = self.rng.choice(free)
        gold = [c for c in free if c != self.wumpus]
        self.gold = self.rng.choice(gold)

    # ---------------- interrogation interne ----------------

    def _orth(self, cell):
        x, y = cell
        return [(x + dx, y + dy) for dx, dy in ORTH
                if 0 <= x + dx < self.n and 0 <= y + dy < self.n]

    def type_of(self, cell):
        """Chaine de type complete de `cell` (verite du monde)."""
        s = ""
        if any(p in self.pits for p in self._orth(cell)):
            s += "B"
        if self.wumpus_alive and any(p == self.wumpus for p in self._orth(cell)):
            s += "S"
        if cell in self.pits:
            s += "P"
        if cell == self.wumpus and self.wumpus_alive:
            s += "U"          # wumpus vivant ici (non demande par le script)
        if cell == self.gold:
            s += "G"
        if not s:
            s = "-"
        return s

    # ---------------- API exigee par Dev_wumpus.py ----------------

    def get_n(self):
        return self.n

    def get_percepts(self):
        """(brise, puanteur, chaine) a la position COURANTE, sans se deplacer.

        L'agent EST en (0,0) au depart : il y percoit donc la brise et la
        puanteur. Ce percept doit etre memorise, sinon tout calcul bayesien
        qui conditionne aux percepts ignores la case de depart est FAUX.
        """
        t = self.type_of(self.pos)
        self.observed[self.pos] = t
        self.visited.add(self.pos)
        return ("B" in t, "S" in t, t)

    def _enter(self, cell):
        """Applique les consequences de l'entree dans `cell`."""
        if self.dead:
            return "X"
        t = self.type_of(cell)
        self.pos = cell
        if "P" in t:
            self.dead = True
            self.cost += DEATH_COST
        if "U" in t:                       # l'agent tombe sur le wumpus : le tue
            self.wumpus_alive = False
            t = t.replace("U", "") + "W"
        self.visited.add(cell)
        self.observed[cell] = t
        return t

    def probe(self, x, y):
        cell = (x, y)
        if self.dead:
            return (0.0, "X")
        dist = abs(x - self.pos[0]) + abs(y - self.pos[1])
        self.cost += MOVE_COST * max(1, dist)
        return (self.cost, self._enter(cell))

    def cautious_probe(self, x, y):
        """Observation sans risque : revele le type, n'entrait pas l'agent.

        Version GENEREUSE : on suppose que l'oracle livre la valeur de brise
        et de puanteur de la cellule distante (ce que Dev_wumpus.py suppose,
        puisqu'il branche dessus exactement comme pour probe()).
        La cellule n'est PAS entree : elle peut donc encore contenir une fosse.
        """
        cell = (x, y)
        self.cost += ARROW_COST
        if self.dead:
            return (self.cost, "X")
        t = self.type_of(cell)
        if "U" in t:                    # fleche bien placee : le wumpus meurt
            self.wumpus_alive = False
            t = t.replace("U", "") + "W"
        self.peeked.add(cell)
        self.observed[cell] = t
        return (self.cost, t)

    def get_cost(self):
        return self.cost

    def get_knowledge(self):
        return dict(self.observed)
