"""Exact tools for finite definite-Horn reconstruction systems.

This module is deliberately small and dependency-free.  Variables are integers
0..n-1.  A rule (premise, head) means that all variables in premise must be
known before head can be derived.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from math import prod
import random
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


@dataclass(frozen=True, order=True)
class Rule:
    premise: frozenset[int]
    head: int

    def __init__(self, premise: Iterable[int], head: int):
        object.__setattr__(self, "premise", frozenset(premise))
        object.__setattr__(self, "head", int(head))


@dataclass
class HornSystem:
    n: int
    rules: Tuple[Rule, ...]

    def __init__(self, n: int, rules: Iterable[Rule | tuple[Iterable[int], int]]):
        if n < 0:
            raise ValueError("n must be nonnegative")
        rr = []
        for r in rules:
            rr.append(r if isinstance(r, Rule) else Rule(r[0], r[1]))
        for r in rr:
            if not (0 <= r.head < n):
                raise ValueError(f"head {r.head} outside 0..{n-1}")
            if any(not (0 <= v < n) for v in r.premise):
                raise ValueError("premise variable outside universe")
        # Duplicate rules are immaterial.
        self.n = n
        self.rules = tuple(sorted(set(rr), key=lambda r: (r.head, len(r.premise), tuple(sorted(r.premise)))))

    def closure(self, seed: Iterable[int], universe: Optional[Iterable[int]] = None) -> frozenset[int]:
        """Compute the least Horn closure in linear time in the incidence size."""
        U = set(range(self.n)) if universe is None else set(universe)
        known = set(seed) & U
        rules = [Rule(r.premise & U, r.head) for r in self.rules if r.head in U]
        remaining = [0] * len(rules)
        watchers: Dict[int, List[int]] = {v: [] for v in U}
        queue: List[int] = []
        for i, r in enumerate(rules):
            missing = r.premise - known
            remaining[i] = len(missing)
            for v in missing:
                watchers.setdefault(v, []).append(i)
            if not missing and r.head not in known:
                known.add(r.head)
                queue.append(r.head)
        pos = 0
        while pos < len(queue):
            v = queue[pos]
            pos += 1
            for i in watchers.get(v, ()):
                remaining[i] -= 1
                if remaining[i] == 0:
                    h = rules[i].head
                    if h not in known:
                        known.add(h)
                        queue.append(h)
        return frozenset(known)

    def projected(self, universe: Iterable[int]) -> "HornSystem":
        U = set(universe)
        # Keep original indexing; variables outside U are never used.
        return HornSystem(self.n, [Rule(r.premise & U, r.head) for r in self.rules if r.head in U])

    def stopping(self, S: Iterable[int], universe: Optional[Iterable[int]] = None) -> bool:
        U = set(range(self.n)) if universe is None else set(universe)
        X = set(S) & U
        if not X:
            return False
        for r in self.rules:
            if r.head in X and not (r.premise & U & X):
                return False
        return True

    def all_minimal_stopping_sets(self, universe: Optional[Iterable[int]] = None,
                                  max_vertices: int = 22) -> Tuple[frozenset[int], ...]:
        U = sorted(set(range(self.n)) if universe is None else set(universe))
        if len(U) > max_vertices:
            raise ValueError(f"brute force limited to {max_vertices} variables")
        stops = []
        for k in range(1, len(U) + 1):
            for comb in combinations(U, k):
                S = frozenset(comb)
                if any(T <= S for T in stops):
                    continue
                if self.stopping(S, U):
                    stops.append(S)
        return tuple(stops)


def _tarjan(vertices: Iterable[int], arcs: Mapping[int, set[int]]) -> List[frozenset[int]]:
    index = 0
    stack: List[int] = []
    onstack = set()
    indices: Dict[int, int] = {}
    low: Dict[int, int] = {}
    out: List[frozenset[int]] = []

    def visit(v: int) -> None:
        nonlocal index
        indices[v] = low[v] = index
        index += 1
        stack.append(v); onstack.add(v)
        for w in arcs.get(v, set()):
            if w not in indices:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in onstack:
                low[v] = min(low[v], indices[w])
        if low[v] == indices[v]:
            comp = set()
            while True:
                w = stack.pop(); onstack.remove(w); comp.add(w)
                if w == v:
                    break
            out.append(frozenset(comp))

    for v in vertices:
        if v not in indices:
            visit(v)
    return out


def _minimal_rules(system: HornSystem, U: set[int]) -> Tuple[Rule, ...]:
    """Remove premise supersets for a common head (same Horn closure)."""
    by_head: Dict[int, List[frozenset[int]]] = {}
    for r in system.rules:
        if r.head not in U:
            continue
        p = r.premise & U
        # A rule whose conclusion already occurs in its premise is a tautology:
        # it is always satisfied, never derives a new variable, and imposes no
        # restriction on stopping sets. Keeping it can create artificial SCC arcs.
        if r.head in p:
            continue
        by_head.setdefault(r.head, []).append(p)
    out = []
    for q, premises in by_head.items():
        unique = sorted(set(premises), key=lambda p: (len(p), tuple(sorted(p))))
        kept = []
        for p in unique:
            if not any(k <= p for k in kept):
                kept.append(p)
        out.extend(Rule(p, q) for p in kept)
    return tuple(out)


@dataclass(frozen=True)
class TerminalBlock:
    vertices: frozenset[int]
    rules: Tuple[Rule, ...]


@dataclass(frozen=True)
class Decomposition:
    blocks: Tuple[TerminalBlock, ...]
    irrelevant: frozenset[int]
    recursion_nodes: int


def decompose_into_terminal_nuclei(system: HornSystem) -> Decomposition:
    """Recursively remove variables derivable from facts and split residual SCCs.

    Every minimal nonempty stopping set is contained in exactly one returned
    terminal block.  The blocks are pairwise disjoint.
    """
    blocks: List[TerminalBlock] = []
    visited: set[frozenset[int]] = set()
    recursion_nodes = 0

    def rec(U: frozenset[int]) -> None:
        nonlocal recursion_nodes
        recursion_nodes += 1
        rules = _minimal_rules(system, set(U))
        local = HornSystem(system.n, rules)
        generated = set(local.closure((), U))
        K = set(U) - generated
        if not K:
            return
        arcs = {v: set() for v in K}
        for r in rules:
            if r.head in K:
                for p in r.premise & K:
                    arcs[p].add(r.head)
        sccs = _tarjan(sorted(K), arcs)
        if len(sccs) == 1:
            block = frozenset(K)
            if block in visited:
                raise AssertionError("recursive decomposition did not shrink")
            visited.add(block)
            # Store rules projected to this terminal block, then normalize.
            brules = _minimal_rules(system, set(block))
            blocks.append(TerminalBlock(block, brules))
            return
        for C in sccs:
            rec(frozenset(C))

    rec(frozenset(range(system.n)))
    all_block_vars = set().union(*(set(b.vertices) for b in blocks)) if blocks else set()
    return Decomposition(tuple(sorted(blocks, key=lambda b: min(b.vertices))),
                         frozenset(set(range(system.n)) - all_block_vars), recursion_nodes)



def minimal_stopping_certificate(system: HornSystem, stopping_set: Iterable[int],
                                 universe: Optional[Iterable[int]] = None):
    """Return a compact certificate that S is an inclusion-minimal nonempty
    stopping set, or None if it is not one.

    For each root x in S, the certificate gives an activation order of the other
    vertices of S.
    At each activation, one original Horn rule has its premise intersected
    with S contained in the already reached variables.

    This is based on the exact characterization: S is minimal stopping iff
    (i) every rule concluding in S has a premise meeting S, and
    (ii) in the projected internal rule system, every singleton {x} generates S.
    """
    S = frozenset(stopping_set)
    U = set(range(system.n)) if universe is None else set(universe)
    S = frozenset(set(S) & U)
    if not S or not system.stopping(S, U):
        return None

    indexed_rules = []
    for idx, rule in enumerate(system.rules):
        if rule.head in S:
            tail = frozenset(rule.premise & S)
            # Stopping-set validity guarantees nonempty tails.
            if not tail:
                return None
            indexed_rules.append((idx, tail, rule.head))

    # Precompute which projected rules become available when a variable is
    # reached. Tautological rules are harmless: their tail contains the head.
    watchers = {v: [] for v in S}
    for local_idx, (_orig_idx, tail, _head) in enumerate(indexed_rules):
        for v in tail:
            watchers[v].append(local_idx)

    certificates = {}
    for root in sorted(S):
        remaining = [len(tail) for _idx, tail, _head in indexed_rules]
        activated = [False] * len(indexed_rules)
        reached = {root}
        queue = [root]
        order = []

        pos = 0
        while pos < len(queue):
            v = queue[pos]
            pos += 1
            for rid in watchers[v]:
                if activated[rid]:
                    continue
                remaining[rid] -= 1
                if remaining[rid] == 0:
                    activated[rid] = True
                    _orig_idx, _tail, head = indexed_rules[rid]
                    if head not in reached:
                        reached.add(head)
                        queue.append(head)
                        order.append((head, _orig_idx))

        if reached != set(S):
            return None
        certificates[root] = tuple(order)

    return {
        "set": S,
        "orders": certificates,
    }


def verify_minimal_stopping_certificate(system: HornSystem, stopping_set: Iterable[int],
                                        certificate,
                                        universe: Optional[Iterable[int]] = None) -> bool:
    """Independently verify a minimal-stopping-set activation certificate."""
    S = frozenset(stopping_set)
    U = set(range(system.n)) if universe is None else set(universe)
    S = frozenset(set(S) & U)
    if not S or not system.stopping(S, U) or not isinstance(certificate, Mapping):
        return False
    if certificate.get("set") != S:
        return False
    orders = certificate.get("orders")
    if not isinstance(orders, Mapping) or set(orders) != set(S):
        return False
    for root in S:
        reached = {root}
        order = orders[root]
        if not isinstance(order, (tuple, list)):
            return False
        seen_heads = set()
        for item in order:
            if not (isinstance(item, (tuple, list)) and len(item) == 2):
                return False
            head, rule_idx = item
            if head not in S or head == root or head in reached or head in seen_heads:
                return False
            if not isinstance(rule_idx, int) or not (0 <= rule_idx < len(system.rules)):
                return False
            rule = system.rules[rule_idx]
            if rule.head != head:
                return False
            tail = set(rule.premise) & set(S)
            if not tail or not tail <= reached:
                return False
            reached.add(head)
            seen_heads.add(head)
        if reached != set(S):
            return False
    return True

def minimal_transversals(edges: Sequence[frozenset[int]], vertices: Sequence[int],
                          max_vertices: int = 24) -> Tuple[frozenset[int], ...]:
    V = sorted(set(vertices))
    if len(V) > max_vertices:
        raise ValueError(f"local enumeration limited to {max_vertices} variables")
    E = [e for e in edges if e]
    out = []
    for k in range(len(V) + 1):
        for comb in combinations(V, k):
            B = frozenset(comb)
            if any(not (B & e) for e in E):
                continue
            if any(T <= B for T in out):
                continue
            out.append(B)
    return tuple(out)


def refine_by_obstruction_components(vertices: Iterable[int],
                                     obstructions: Sequence[frozenset[int]]):
    """Canonical finest disjoint-support factorization of a blocker hypergraph.

    Build the co-obstruction graph: two variables are adjacent when they occur
    together in a minimal obstruction. Its connected components are exactly
    the finest partition for which every obstruction is contained in one part.
    Variables in no obstruction are irrelevant to inclusion-minimal generators.
    """
    active = set().union(*(set(S) for S in obstructions)) if obstructions else set()
    parent = {v: v for v in active}
    rank = {v: 0 for v in active}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb:
            return
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1

    for S in obstructions:
        ss = sorted(S)
        for v in ss[1:]:
            union(ss[0], v)
    comps = {}
    for v in active:
        comps.setdefault(find(v), set()).add(v)
    return tuple(sorted((frozenset(C) for C in comps.values()), key=lambda C: min(C)))


def factor_minimal_generators(system: HornSystem, max_block_size: int = 22):
    """Factor all inclusion-minimal generators into terminal, then canonical
    obstruction-support components. The second refinement can split a coarse
    SCC terminal block when its minimal obstructions have disjoint supports.
    """
    dec = decompose_into_terminal_nuclei(system)
    local_factors = []
    for block in dec.blocks:
        local = HornSystem(system.n, block.rules)
        obs = local.all_minimal_stopping_sets(block.vertices, max_vertices=max_block_size)
        for comp in refine_by_obstruction_components(block.vertices, obs):
            comp_obs = tuple(S for S in obs if S <= comp)
            trans = minimal_transversals(comp_obs, sorted(comp), max_vertices=max_block_size)
            local_factors.append((comp, comp_obs, trans))
    return dec, tuple(local_factors)


def factor_statistics(local_factors, weights: Optional[Mapping[int, int | float | Fraction]] = None):
    """Count minimal generators and exact min-cost solutions using local factors."""
    if weights is None:
        weights = {}
    norm_w = {v: Fraction(weights.get(v, 1)) for block, _, _ in local_factors for v in block}
    total_count = 1
    min_cost = Fraction(0)
    optimal_count = 1
    for _, _, gens in local_factors:
        if not gens:
            return {"total_minimal_generators": 0, "minimum_cost": None,
                    "optimal_generators": 0, "marginals": {}}
        total_count *= len(gens)
        costs = [sum((norm_w[v] for v in B), Fraction(0)) for B in gens]
        m = min(costs)
        min_cost += m
        optimal_count *= sum(c == m for c in costs)
    marginals = {}
    for block, _, gens in local_factors:
        costs = [sum((norm_w[v] for v in B), Fraction(0)) for B in gens]
        local_min = min(costs)
        opt = [B for B, c in zip(gens, costs) if c == local_min]
        for v in block:
            marginals[v] = {
                "uniform_all": Fraction(sum(v in B for B in gens), len(gens)),
                "uniform_optimal": Fraction(sum(v in B for B in opt), len(opt)),
                "count_all_local": sum(v in B for B in gens),
                "count_optimal_local": sum(v in B for B in opt),
            }
    return {"total_minimal_generators": total_count,
            "minimum_cost": min_cost,
            "optimal_generators": optimal_count,
            "marginals": marginals}


def factorized_generator_polynomial(local_factors, weights: Optional[Mapping[int, int | float | Fraction]] = None):
    """Return product factors as dictionaries cost -> multiplicity (exact Fraction costs)."""
    weights = weights or {}
    result = {Fraction(0): 1}
    for block, _, gens in local_factors:
        local = {}
        for B in gens:
            c = sum((Fraction(weights.get(v, 1)) for v in B), Fraction(0))
            local[c] = local.get(c, 0) + 1
        nxt = {}
        for a, ca in result.items():
            for b, cb in local.items():
                nxt[a + b] = nxt.get(a + b, 0) + ca * cb
        result = nxt
    return result


def robust_local_transversals(obstructions: Sequence[frozenset[int]], vertices: Sequence[int],
                              r: int, max_vertices: int = 22):
    """Inclusion-minimal seeds that survive any r selected-variable failures."""
    if r < 0:
        raise ValueError("r must be nonnegative")
    V = sorted(set(vertices))
    if len(V) > max_vertices:
        raise ValueError(f"local enumeration limited to {max_vertices} variables")
    edges = list(obstructions)
    out = []
    for k in range(len(V) + 1):
        for comb in combinations(V, k):
            B = frozenset(comb)
            if any(len(B & e) < r + 1 for e in edges):
                continue
            if any(T <= B for T in out):
                continue
            out.append(B)
    return tuple(out)


def independent_failure_reliability(seed: Iterable[int], obstructions: Sequence[frozenset[int]],
                                     failure_probabilities: Mapping[int, float]):
    """Exact local failure reliability for a fixed seed; probabilities are Fractions."""
    B = sorted(set(seed))
    q = {v: Fraction(failure_probabilities.get(v, 0)) for v in B}
    total = Fraction(0)
    for mask in range(1 << len(B)):
        alive = {v for i, v in enumerate(B) if not (mask >> i) & 1}
        p = Fraction(1)
        for i, v in enumerate(B):
            p *= q[v] if ((mask >> i) & 1) else (1 - q[v])
        if all(alive & e for e in obstructions):
            total += p
    return total


def product_failure_reliability(local_factors, local_seeds: Mapping[frozenset[int], Iterable[int]],
                                 failure_probabilities: Mapping[int, float]):
    R = Fraction(1)
    for block, obs, _ in local_factors:
        seed = local_seeds[block]
        R *= independent_failure_reliability(seed, obs, failure_probabilities)
    return R


def random_factorized_minimal_generator(local_factors, rng: Optional[random.Random] = None):
    rng = rng or random.Random()
    result = set()
    for _, _, gens in local_factors:
        if not gens:
            raise ValueError("empty local generator family")
        result.update(rng.choice(gens))
    return frozenset(result)
