"""Reliability and fault-tolerant seeding on factorized Horn nuclei.

All probabilities and costs are represented exactly with fractions / integers.
The local state space is exponential in a terminal nucleus, not globally.
"""
from __future__ import annotations
from fractions import Fraction
from itertools import combinations
from typing import Iterable, Mapping, Sequence, Optional

from horn_nuclei import factor_minimal_generators, robust_local_transversals


def as_fraction(x):
    if isinstance(x, Fraction):
        return x
    if isinstance(x, int):
        return Fraction(x)
    # Decimal string avoids binary-float artifacts for user-supplied probabilities.
    return Fraction(str(x))


def local_reliability(seed: Iterable[int], obstructions: Sequence[frozenset[int]],
                      failure_probabilities: Mapping[int, object]) -> Fraction:
    """Probability the surviving members of seed still hit every obstruction.

    Failures are independent by variable.  Returns an exact rational.
    """
    B = tuple(sorted(set(seed)))
    q = {v: as_fraction(failure_probabilities.get(v, 0)) for v in B}
    if any(p < 0 or p > 1 for p in q.values()):
        raise ValueError("failure probabilities must lie in [0,1]")
    if any(not (set(B) & set(S)) for S in obstructions):
        return Fraction(0)
    total = Fraction(0)
    for mask in range(1 << len(B)):
        alive = {v for i, v in enumerate(B) if not ((mask >> i) & 1)}
        prob = Fraction(1)
        for i, v in enumerate(B):
            prob *= q[v] if ((mask >> i) & 1) else (1 - q[v])
        if all(alive.intersection(S) for S in obstructions):
            total += prob
    return total


def enumerate_local_options(vertices: Iterable[int], obstructions: Sequence[frozenset[int]],
                            costs: Mapping[int, int], failures: Mapping[int, object]):
    """Best reliability for each exact local inspection cost."""
    V = tuple(sorted(set(vertices)))
    best = {}
    best_seed = {}
    for mask in range(1 << len(V)):
        B = frozenset(V[i] for i in range(len(V)) if (mask >> i) & 1)
        c = sum(int(costs.get(v, 1)) for v in B)
        r = local_reliability(B, obstructions, failures)
        if c not in best or r > best[c] or (r == best[c] and tuple(sorted(B)) < tuple(sorted(best_seed[c]))):
            best[c] = r
            best_seed[c] = B
    return [(c, best[c], best_seed[c]) for c in sorted(best)]


def optimize_reliability_under_budget(system, budget: int,
                                      costs: Optional[Mapping[int, int]] = None,
                                      failure_probabilities: Optional[Mapping[int, object]] = None,
                                      max_block_size: int = 20):
    """Choose an initial inspection set maximizing survival reliability.

    A selected variable v costs costs[v] and independently fails with
    probability failure_probabilities[v].  Among seeds with total cost <=budget,
    maximize the probability that the retained seed still generates the system.

    Uses exact rational DP over disjoint terminal nuclei.
    """
    if budget < 0:
        raise ValueError("budget must be nonnegative")
    costs = costs or {}
    failures = failure_probabilities or {}
    if any(int(c) <= 0 for c in costs.values()):
        raise ValueError("inspection costs must be positive integers")
    dec, factors = factor_minimal_generators(system, max_block_size=max_block_size)
    # dp[cost] = (best exact reliability, tuple of local selected sets)
    dp = {0: (Fraction(1), ())}
    local_tables = []
    for block, obs, _gens in factors:
        options = enumerate_local_options(block, obs, costs, failures)
        local_tables.append((block, options))
        ndp = {}
        for old_cost, (old_rel, old_choices) in dp.items():
            for local_cost, local_rel, local_seed in options:
                c = old_cost + local_cost
                if c > budget:
                    continue
                rel = old_rel * local_rel
                prev = ndp.get(c)
                candidate = (rel, old_choices + (local_seed,))
                if prev is None or rel > prev[0]:
                    ndp[c] = candidate
        dp = ndp
    if not dp:
        return {"feasible": False, "budget": budget, "reliability": Fraction(0), "seed": frozenset(),
                "cost": None, "blocks": len(factors)}
    # Max reliability first, then min cost.
    best_cost, (best_rel, choices) = min(dp.items(), key=lambda kv: (-kv[1][0], kv[0]))
    seed = frozenset().union(*choices) if choices else frozenset()
    return {"feasible": True, "budget": budget, "cost": best_cost,
            "reliability": best_rel, "seed": seed, "blocks": len(factors),
            "local_choices": choices, "local_tables": local_tables,
            "decomposition": dec}


def robust_factorized_seeds(system, failures_tolerated: int, max_block_size: int = 20):
    """Return local inclusion-minimal r-fault-tolerant seeds for every nucleus.

    A global seed survives any <=r selected-variable failures iff it intersects
    every minimal stopping set in at least r+1 variables.  Since obstruction
    supports lie in disjoint nuclei, the global robust family is their product.
    """
    dec, factors = factor_minimal_generators(system, max_block_size=max_block_size)
    out = []
    for block, obs, _ in factors:
        local = robust_local_transversals(obs, block, failures_tolerated, max_vertices=max_block_size)
        out.append((block, local))
    return dec, tuple(out)
