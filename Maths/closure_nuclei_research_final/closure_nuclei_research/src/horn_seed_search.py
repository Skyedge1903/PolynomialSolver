"""Exact seed search for finite definite-Horn reconstruction systems.

The key oracle extracts an inclusion-minimal stopping set disjoint from a
non-generating seed by greedily extending its Horn closure to a maximal proper
closed set.  This gives an exact branch-and-bound / bounded-obstruction FPT
algorithm without enumerating all minimal stopping sets in advance.

All costs are converted to exact Fractions.  No third-party dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Dict, Iterable, Mapping, Optional, Sequence, Tuple, FrozenSet, Any

from .horn_nuclei import HornSystem, minimal_stopping_certificate, verify_minimal_stopping_certificate


def _fraction(x: Any) -> Fraction:
    if isinstance(x, Fraction):
        return x
    if isinstance(x, float):
        return Fraction(str(x))
    return Fraction(x)



class _RollbackClosure:
    """Incremental Horn closure with transactional single-variable insertion."""
    def __init__(self, system: HornSystem, closed_seed: Iterable[int]):
        self.system = system
        self.known = set(system.closure(closed_seed))
        self.remaining = []
        self.watchers = {v: [] for v in range(system.n)}
        for rid, rule in enumerate(system.rules):
            missing = rule.premise - self.known
            self.remaining.append(len(missing))
            for v in missing:
                self.watchers[v].append(rid)
            if not missing and rule.head not in self.known:
                raise AssertionError("seed supplied to rollback engine is not closed")

    def try_add(self, variable: int) -> bool:
        """Commit variable if its closure stays proper; otherwise rollback."""
        if variable in self.known:
            return True
        queue = [variable]
        added = [variable]
        decremented = []
        self.known.add(variable)
        pos = 0
        while pos < len(queue) and len(self.known) < self.system.n:
            v = queue[pos]
            pos += 1
            for rid in self.watchers[v]:
                self.remaining[rid] -= 1
                decremented.append(rid)
                if self.remaining[rid] == 0:
                    h = self.system.rules[rid].head
                    if h not in self.known:
                        self.known.add(h)
                        added.append(h)
                        queue.append(h)
        if len(self.known) == self.system.n:
            for v in reversed(added):
                self.known.remove(v)
            for rid in reversed(decremented):
                self.remaining[rid] += 1
            return False
        return True

def maximal_proper_closed_extension(
    system: HornSystem,
    closed_set: Iterable[int],
    order: Optional[Sequence[int]] = None,
) -> frozenset[int]:
    """Extend a proper closed set to a maximal proper closed set.

    Greedy invariant: C remains closed and proper.  A rejected vertex v has
    cl(C_old U {v}) = V; by monotonicity it remains impossible to add later.
    At termination every v outside C individually forces V, hence no proper
    closed strict superset of C exists.
    """
    n = system.n
    C = set(system.closure(closed_set))
    if len(C) == n:
        raise ValueError("input closure is already the whole universe")
    seq = list(range(n)) if order is None else list(order)
    if sorted(seq) != list(range(n)):
        raise ValueError("order must be a permutation of all variables")
    engine = _RollbackClosure(system, C)
    for v in seq:
        if v not in engine.known:
            engine.try_add(v)
    C = engine.known
    # The one-pass greedy invariant proves maximality: every rejected variable
    # already forced V from an earlier, smaller closed set; monotonicity keeps
    # it forcing V after later accepted additions.
    if len(C) == n or system.closure(C) != frozenset(C):
        raise AssertionError("extension is not a proper closed set")
    return frozenset(C)


def extract_minimal_stopping_set(
    system: HornSystem,
    seed: Iterable[int],
    order: Optional[Sequence[int]] = None,
) -> Optional[frozenset[int]]:
    """Return a minimal stopping set disjoint from cl(seed), or None if seed wins.

    Proof: C=cl(seed) is a proper closed set.  Extend it to a maximal proper
    closed set C*.  Its complement S=V\\C* is a minimal nonempty stopping set,
    and S is disjoint from C, hence from seed.
    """
    C = system.closure(seed)
    if len(C) == system.n:
        return None
    Cstar = maximal_proper_closed_extension(system, C, order)
    S = frozenset(set(range(system.n)) - set(Cstar))
    if not S or not system.stopping(S):
        raise AssertionError("complement of coatom is not a stopping set")
    if S & set(C):
        raise AssertionError("obstruction intersects the original seed closure")
    return S


def _greedy_upper_bound(system: HornSystem, weights: Mapping[int, Fraction], order=None):
    B: set[int] = set()
    while len(system.closure(B)) < system.n:
        S = extract_minimal_stopping_set(system, B, order)
        if S is None:
            break
        choices = sorted(S, key=lambda v: (weights[v], v))
        if not choices:
            raise AssertionError("empty obstruction")
        B.add(choices[0])
    if len(system.closure(B)) != system.n:
        raise AssertionError("greedy construction did not produce a generator")
    return frozenset(B)


def _packing_lower_bound(
    known_obstructions: Sequence[frozenset[int]],
    seed: set[int],
    forbidden: set[int],
    weights: Mapping[int, Fraction],
):
    """A valid lower bound from a greedy pairwise-disjoint obstruction packing."""
    residuals = []
    for S in known_obstructions:
        if S & seed:
            continue
        A = frozenset(S - forbidden)
        if not A:
            return None, (), None  # infeasible node
        residuals.append(A)
    residuals = sorted(set(residuals), key=lambda A: (len(A), min(weights[v] for v in A), tuple(sorted(A))))
    used: set[int] = set()
    picked = []
    lb = Fraction(0)
    for A in residuals:
        if not (set(A) & used):
            picked.append(A)
            used.update(A)
            lb += min(weights[v] for v in A)
    return lb, tuple(picked), residuals[0] if residuals else None


@dataclass
class SearchResult:
    seed: frozenset[int]
    cost: Fraction
    nodes: int
    obstruction_count: int
    greedy_seed: frozenset[int]
    greedy_cost: Fraction
    lower_bound_prunes: int
    infeasible_prunes: int
    certificate: Optional[dict] = None


def minimum_weight_generator(
    system: HornSystem,
    weights: Optional[Mapping[int, Any]] = None,
    *,
    obstruction_orders: Optional[Sequence[Sequence[int]]] = None,
    keep_certificate: bool = False,
    node_limit: Optional[int] = None,
) -> SearchResult:
    """Find an exact minimum-cost generating seed by obstruction branch-and-bound.

    This is exact but exponential in the worst case.  Each branch uses a
    minimal stopping set S disjoint from the current closure: every completion
    must select at least one variable of S.  Branches are disjointly partitioned
    by the first selected variable in S.
    """
    w = {v: _fraction((weights or {}).get(v, 1)) for v in range(system.n)}
    if any(x <= 0 for x in w.values()):
        raise ValueError("weights must be strictly positive")
    orders = list(obstruction_orders or [tuple(range(system.n))])
    for order in orders:
        if sorted(order) != list(range(system.n)):
            raise ValueError("each obstruction order must be a permutation")

    greedy = _greedy_upper_bound(system, w, orders[0] if orders else None)
    best_seed = greedy
    best_cost = sum((w[v] for v in greedy), Fraction(0))
    greedy_cost = best_cost

    known: list[frozenset[int]] = []
    known_set = set()
    nodes = lower_prunes = infeasible_prunes = 0
    memo = set()
    proof_nodes = [] if keep_certificate else None

    def get_obstruction(B: set[int]) -> Optional[frozenset[int]]:
        candidates = []
        for order in orders:
            S = extract_minimal_stopping_set(system, B, order)
            if S is None:
                return None
            candidates.append(S)
        S = min(candidates, key=lambda X: (len(X), sum((w[v] for v in X), Fraction(0)), tuple(sorted(X))))
        if S not in known_set:
            known_set.add(S)
            known.append(S)
        return S

    # Iterative depth-first branch-and-bound avoids recursion-depth failures on
    # long chains of independent obstructions.
    stack = [(set(), set(), Fraction(0))]
    while stack:
        B, F, current_cost = stack.pop()
        nodes += 1
        if node_limit is not None and nodes > node_limit:
            raise RuntimeError(f"node limit {node_limit} exceeded")
        key = (frozenset(B), frozenset(F))
        if key in memo:
            continue
        memo.add(key)
        pnode = {"B": sorted(B), "F": sorted(F), "cost": str(current_cost)} if keep_certificate else None
        if pnode is not None:
            proof_nodes.append(pnode)

        if current_cost >= best_cost:
            lower_prunes += 1
            if pnode is not None:
                pnode.update(status="cost_prune", incumbent=str(best_cost))
            continue
        C = system.closure(B)
        if len(C) == system.n:
            best_seed = frozenset(B)
            best_cost = current_cost
            if pnode is not None:
                pnode.update(status="solution", cost=str(current_cost))
            continue

        Snew = get_obstruction(B)
        if Snew is None:
            raise AssertionError("non-generating seed returned no obstruction")

        residuals = []
        infeasible = False
        for S in known:
            if S & B:
                continue
            A = frozenset(S - F)
            if not A:
                infeasible = True
                if pnode is not None:
                    pnode.update(status="infeasible", obstruction=sorted(S))
                break
            residuals.append(A)
        if infeasible:
            infeasible_prunes += 1
            continue
        if not residuals:
            residuals = [Snew - F]
        ordered = sorted(set(residuals), key=lambda A: (len(A), min(w[v] for v in A), tuple(sorted(A))))
        used = set(); packing = []; lb = Fraction(0)
        for A in ordered:
            if not A:
                infeasible = True
                break
            if not (set(A) & used):
                packing.append(A); used.update(A)
                lb += min(w[v] for v in A)
        if infeasible:
            infeasible_prunes += 1
            if pnode is not None:
                pnode.update(status="infeasible")
            continue
        if current_cost + lb >= best_cost:
            lower_prunes += 1
            if pnode is not None:
                pnode.update(status="packing_prune", lower_bound=str(lb),
                              packing=[sorted(A) for A in packing], incumbent=str(best_cost))
            continue

        branch_set = min(ordered, key=lambda A: (len(A), min(w[v] for v in A), tuple(sorted(A))))
        branch = sorted(branch_set, key=lambda v: (w[v], v))
        if pnode is not None:
            pnode.update(status="branch", obstruction=sorted(branch_set))
        # Push in reverse so the cheapest choice is visited first.
        for i in reversed(range(len(branch))):
            v = branch[i]
            child_F = F | set(branch[:i])
            child_B = B | {v}
            stack.append((child_B, child_F, current_cost + w[v]))
    cert = None
    if keep_certificate:
        cert = {
            "n": system.n,
            "rules": [{"premise": sorted(r.premise), "head": r.head} for r in system.rules],
            "weights": {str(v): str(w[v]) for v in range(system.n)},
            "optimal_seed": sorted(best_seed),
            "optimal_cost": str(best_cost),
            "nodes": proof_nodes,
            "obstructions": [sorted(S) for S in known],
        }
    return SearchResult(best_seed, best_cost, nodes, len(known), greedy, greedy_cost,
                        lower_prunes, infeasible_prunes, cert)


def verify_obstruction_oracle(system: HornSystem, seed: Iterable[int], S: Iterable[int]) -> bool:
    """Independent polynomial-size check of an oracle's output."""
    B = set(seed)
    C = set(system.closure(B))
    S = frozenset(S)
    if len(C) == system.n or S & C:
        return False
    if not system.stopping(S):
        return False
    cert = minimal_stopping_certificate(system, S)
    return cert is not None and verify_minimal_stopping_certificate(system, S, cert)


def _find_robustness_violation(system: HornSystem, seed: set[int], r: int):
    """Return a failure set F (|F|<=r) for which seed\\F does not generate V."""
    from itertools import combinations
    if r < 0:
        raise ValueError("r must be nonnegative")
    if len(seed) < r:
        failures = [frozenset(seed)]
    else:
        failures = [frozenset(c) for c in combinations(sorted(seed), r)]
    full = frozenset(range(system.n))
    for F in failures:
        remaining = seed - set(F)
        if system.closure(remaining) != full:
            return F, frozenset(remaining)
    return None


def is_r_robust_generator(system: HornSystem, seed: Iterable[int], r: int) -> bool:
    """Check whether every deletion of at most r seed variables still generates V."""
    B = set(seed)
    if r < 0:
        raise ValueError("r must be nonnegative")
    return _find_robustness_violation(system, B, r) is None


@dataclass
class RobustSearchResult:
    seed: Optional[frozenset[int]]
    cardinality: Optional[int]
    nodes: int
    obstruction_count: int
    infeasible_prunes: int


def minimum_cardinality_robust_generator(
    system: HornSystem,
    r: int,
    *,
    node_limit: Optional[int] = None,
) -> RobustSearchResult:
    """Find a minimum-cardinality seed surviving any r seed-variable failures.

    At a non-robust partial seed B, find F subset B, |F|<=r, such that B\\F
    does not generate.  The obstruction oracle returns a minimal stopping set
    S disjoint from cl(B\\F), so |S intersect B|<=r.  Every robust extension
    must add at least r+1-|S intersect B| new variables from S; branch over
    all such subsets.
    """
    from itertools import combinations
    if r < 0:
        raise ValueError("r must be nonnegative")
    n = system.n
    full_seed = frozenset(range(n))
    if not is_r_robust_generator(system, full_seed, r):
        return RobustSearchResult(None, None, 0, 0, 1)

    # Construct a feasible upper bound by repeatedly satisfying the current
    # violated obstruction to multiplicity r+1.
    greedy: set[int] = set()
    while True:
        violation = _find_robustness_violation(system, greedy, r)
        if violation is None:
            break
        F, remaining_seed = violation
        S = extract_minimal_stopping_set(system, remaining_seed)
        if S is None:
            raise AssertionError("failed greedy seed produced no obstruction")
        deficit = r + 1 - len(S & greedy)
        available = sorted(S - greedy)
        if deficit <= 0 or len(available) < deficit:
            raise AssertionError("full universe is robust but greedy obstruction cannot be repaired")
        greedy.update(available[:deficit])
    best = frozenset(greedy)
    best_size = len(best)
    nodes = infeasible = 0
    obstruction_pool: set[frozenset[int]] = set()
    seen: set[frozenset[int]] = set()
    stack = [frozenset()]

    while stack:
        Bf = stack.pop()
        if Bf in seen:
            continue
        seen.add(Bf)
        nodes += 1
        if node_limit is not None and nodes > node_limit:
            raise RuntimeError(f"node limit {node_limit} exceeded")
        B = set(Bf)
        if len(B) >= best_size:
            continue

        violation = _find_robustness_violation(system, B, r)
        if violation is None:
            best = Bf
            best_size = len(B)
            continue
        F, remaining_seed = violation
        S = extract_minimal_stopping_set(system, remaining_seed)
        if S is None:
            raise AssertionError("failed seed produced no obstruction")
        obstruction_pool.add(S)
        already = len(S & B)
        deficit = r + 1 - already
        candidates = sorted(S - B)
        if deficit <= 0:
            raise AssertionError("robustness violation did not violate its obstruction")
        if len(candidates) < deficit or len(B) + deficit >= best_size:
            infeasible += 1
            continue
        branches = [frozenset(B | set(A))
                    for A in combinations(candidates, deficit)]
        # Prefer adding lexicographically early subsets first; the stack is LIFO.
        for child in reversed(branches):
            stack.append(child)

    if not is_r_robust_generator(system, best, r):
        raise AssertionError("robust solver returned a non-robust seed")
    return RobustSearchResult(best, best_size, nodes, len(obstruction_pool), infeasible)

def largest_dependency_scc_size(system: HornSystem) -> int:
    """Return a certified upper bound on the size of any minimal stopping set.

    Every minimal stopping set avoids cl(empty) and is strongly connected in
    the dependency digraph induced by the remaining variables, with arcs p -> q
    for p in a non-tautological premise of a rule P -> q.  Kosaraju is iterative.
    """
    n = system.n
    # No stopping set can contain a variable in cl(empty): choose the first
    # such variable in a forward-chaining derivation and its rule has no
    # premise in the stopping set.  Removing facts can only tighten the bound.
    active = set(range(n)) - set(system.closure(()))
    adj = [set() for _ in range(n)]
    rev = [set() for _ in range(n)]
    for rule in system.rules:
        if rule.head not in active or rule.head in rule.premise:
            continue
        for p in (rule.premise & active):
            if p != rule.head and rule.head not in adj[p]:
                adj[p].add(rule.head)
                rev[rule.head].add(p)

    seen = set()
    order = []
    for root in sorted(active):
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(adj[root]))]
        while stack:
            v, children = stack[-1]
            try:
                w = next(children)
            except StopIteration:
                order.append(v)
                stack.pop()
                continue
            if w not in seen:
                seen.add(w)
                stack.append((w, iter(adj[w])))

    seen.clear()
    largest = 0
    for root in reversed(order):
        if root in seen:
            continue
        seen.add(root)
        component_size = 0
        stack = [root]
        while stack:
            v = stack.pop()
            component_size += 1
            for w in rev[v]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        largest = max(largest, component_size)
    return largest


@dataclass
class PrimalDualResult:
    """A feasible seed together with exact primal/dual certificates."""
    seed: frozenset[int]
    cost: Fraction
    dual_value: Fraction
    max_obstruction_seen: int
    sigma_upper_bound: int
    nodes: int
    dual_obstructions: Tuple[Tuple[frozenset[int], Fraction], ...]
    loads: Mapping[int, Fraction]

    @property
    def approximation_factor_bound(self) -> int:
        return self.sigma_upper_bound


def primal_dual_generator(
    system: HornSystem,
    weights: Optional[Mapping[int, Any]] = None,
    *,
    order: Optional[Sequence[int]] = None,
) -> PrimalDualResult:
    """Build a polynomial-time sigma-approximate generator with a dual certificate.

    This is the primal-dual algorithm for weighted hitting set, but the
    hyperedges (minimal stopping sets) are generated lazily by the polynomial
    coatom oracle.  If sigma is the maximum size of an inclusion-minimal
    stopping set of the instance, the returned seed costs at most sigma times
    optimum.  The algorithm does not need sigma as input.

    The exact rational dual certificate consists of obstructions S and values
    y_S >= 0 satisfying sum_{S contains v} y_S <= w(v) for every variable v.
    """
    w = {v: _fraction((weights or {}).get(v, 1)) for v in range(system.n)}
    if any(value <= 0 for value in w.values()):
        raise ValueError("weights must be strictly positive")
    if order is not None and sorted(order) != list(range(system.n)):
        raise ValueError("order must be a permutation of all variables")

    seed: set[int] = set()
    loads = {v: Fraction(0) for v in range(system.n)}
    dual: list[Tuple[frozenset[int], Fraction]] = []
    seen: set[frozenset[int]] = set()
    nodes = 0

    while True:
        nodes += 1
        S = extract_minimal_stopping_set(system, seed, order)
        if S is None:
            break
        if S in seen:
            raise AssertionError("oracle repeated an obstruction not hit by the seed")
        seen.add(S)
        slack = min(w[v] - loads[v] for v in S)
        if slack <= 0:
            raise AssertionError("an unselected saturated variable appeared in a fresh obstruction")
        dual.append((S, slack))
        for v in S:
            loads[v] += slack
        saturated = {v for v in S if loads[v] == w[v]}
        if not saturated:
            raise AssertionError("dual update saturated no variable")
        seed.update(saturated)

    cost = sum((w[v] for v in seed), Fraction(0))
    dual_value = sum((y for _S, y in dual), Fraction(0))
    if system.closure(seed) != frozenset(range(system.n)):
        raise AssertionError("primal-dual algorithm failed to produce a generator")
    if any(loads[v] > w[v] for v in range(system.n)):
        raise AssertionError("dual certificate violates a variable capacity")
    # Every selected variable is saturated and cannot occur in later obstructions.
    if any(loads[v] != w[v] for v in seed):
        raise AssertionError("selected variable is not dual-saturated")
    return PrimalDualResult(
        frozenset(seed), cost, dual_value,
        max((len(S) for S, _y in dual), default=0),
        largest_dependency_scc_size(system),
        nodes, tuple(dual), dict(loads),
    )


def verify_primal_dual_certificate(
    system: HornSystem,
    weights: Optional[Mapping[int, Any]],
    result: PrimalDualResult,
) -> bool:
    """Independently verify primal feasibility and the fractional hitting dual."""
    w = {v: _fraction((weights or {}).get(v, 1)) for v in range(system.n)}
    if any(x <= 0 for x in w.values()):
        return False
    if system.closure(result.seed) != frozenset(range(system.n)):
        return False
    if result.cost != sum((w[v] for v in result.seed), Fraction(0)):
        return False
    loads = {v: Fraction(0) for v in range(system.n)}
    dual_sum = Fraction(0)
    for S, y in result.dual_obstructions:
        if y <= 0 or not system.stopping(S):
            return False
        cert = minimal_stopping_certificate(system, S)
        if cert is None:
            return False
        dual_sum += y
        for v in S:
            loads[v] += y
    if dual_sum != result.dual_value:
        return False
    if any(loads[v] > w[v] for v in range(system.n)):
        return False
    if any(loads[v] != w[v] for v in result.seed):
        return False
    if result.cost > result.sigma_upper_bound * result.dual_value:
        return False
    if result.sigma_upper_bound != largest_dependency_scc_size(system):
        return False
    if result.max_obstruction_seen > result.sigma_upper_bound:
        return False
    return True
