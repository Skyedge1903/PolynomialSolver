"""Set-cover hardness reduction, primal-dual approximation, and robustness scale.

No network access or third-party dependency is used.
"""
from __future__ import annotations

import itertools
import json
import random
import sys
import time
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))

from closure_nuclei_research.src.horn_nuclei import HornSystem
from closure_nuclei_research.src.horn_seed_search import (
    minimum_weight_generator,
    primal_dual_generator,
    verify_primal_dual_certificate,
    minimum_cardinality_robust_generator,
)


def set_cover_reduction(universe_size: int, sets: list[set[int]]):
    """Encode Set Cover as weighted Horn seed selection.

    Variables 0..u-1 are universe elements; u..u+m-1 are set selectors.
    Rules: selector_j -> element_u for membership; all-elements -> selector_j.
    """
    u, m = universe_size, len(sets)
    if u <= 0 or m <= 0:
        raise ValueError("universe and set family must be nonempty")
    if set().union(*sets) != set(range(u)):
        raise ValueError("every universe element must be covered")
    rules = []
    for j, subset in enumerate(sets):
        selector = u + j
        for x in sorted(subset):
            rules.append(({selector}, x))
        rules.append((set(range(u)), selector))
    H = HornSystem(u + m, rules)
    weights = {x: Fraction(m + 1) for x in range(u)}
    weights.update({u + j: Fraction(1) for j in range(m)})
    return H, weights


def brute_set_cover(sets: list[set[int]], universe_size: int) -> int:
    m = len(sets)
    for k in range(m + 1):
        for chosen in itertools.combinations(range(m), k):
            covered = set().union(*(sets[j] for j in chosen)) if chosen else set()
            if covered == set(range(universe_size)):
                return k
    raise AssertionError("full set family was assumed to cover the universe")


def brute_optimum(H: HornSystem, weights: dict[int, Fraction]) -> Fraction:
    best = None
    for mask in range(1 << H.n):
        B = {v for v in range(H.n) if mask & (1 << v)}
        if H.closure(B) == frozenset(range(H.n)):
            value = sum((weights[v] for v in B), Fraction(0))
            if best is None or value < best:
                best = value
    if best is None:
        raise AssertionError("the full variable set should always be a generator")
    return best


def minimal_stopping_sets(H: HornSystem):
    stopping = []
    for mask in range(1, 1 << H.n):
        S = frozenset(v for v in range(H.n) if mask & (1 << v))
        if H.stopping(S):
            stopping.append(S)
    out = []
    for S in stopping:
        if not any(T < S for T in stopping):
            out.append(S)
    return out


def main():
    start = time.perf_counter()
    rng = random.Random(20261207)

    # 100 random Set Cover instances, each checked against both direct Set Cover
    # enumeration and weighted Horn minimum-generator search.
    set_cover_checks = []
    for trial in range(100):
        u = rng.randint(3, 7)
        m = rng.randint(3, 9)
        sets = [{x for x in range(u) if rng.random() < 0.42} for _ in range(m)]
        for x in range(u):
            if not any(x in subset for subset in sets):
                sets[rng.randrange(m)].add(x)
        H, weights = set_cover_reduction(u, sets)
        expected = brute_set_cover(sets, u)
        got = minimum_weight_generator(H, weights)
        if got.cost != expected or any(v < u for v in got.seed):
            raise AssertionError((trial, sets, expected, got))
        # Check the claimed obstruction stars and their maximum size.
        expected_obstructions = {
            frozenset({x} | {u + j for j, S in enumerate(sets) if x in S})
            for x in range(u)
        }
        actual_obstructions = set(minimal_stopping_sets(H))
        if actual_obstructions != expected_obstructions:
            raise AssertionError((trial, expected_obstructions, actual_obstructions))
        sigma = max(map(len, expected_obstructions))
        set_cover_checks.append({"universe": u, "sets": m, "cover_optimum": expected,
                                 "horn_cost": str(got.cost), "sigma": sigma,
                                 "search_nodes": got.nodes})

    # 50 parameterized unweighted clone reductions: existence of a Horn seed
    # of size <= k is checked by enumerating all candidate seeds of that size.
    clone_checks = 0
    for trial in range(50):
        u = rng.randint(2, 5)
        m = rng.randint(3, 7)
        sets = [{x for x in range(u) if rng.random() < 0.45} for _ in range(m)]
        for x in range(u):
            if not any(x in subset for subset in sets):
                sets[rng.randrange(m)].add(x)
        cover_opt = brute_set_cover(sets, u)
        k = rng.randint(1, min(m, 4))
        copies = k + 1
        clone = lambda x, a: x * copies + a
        selector = lambda j: u * copies + j
        all_clones = {clone(x, a) for x in range(u) for a in range(copies)}
        rules = []
        for j, subset in enumerate(sets):
            for x in subset:
                for a in range(copies):
                    rules.append(({selector(j)}, clone(x, a)))
            rules.append((all_clones, selector(j)))
        H = HornSystem(u * copies + m, rules)
        has_horn_seed = False
        for size in range(k + 1):
            for chosen in itertools.combinations(range(H.n), size):
                if H.closure(chosen) == frozenset(range(H.n)):
                    has_horn_seed = True
                    if any(v < u * copies for v in chosen):
                        raise AssertionError((trial, "clone seed unexpectedly uses a clone", chosen))
                    selected_sets = {v - u * copies for v in chosen}
                    if set().union(*(sets[j] for j in selected_sets)) != set(range(u)):
                        raise AssertionError((trial, "selected selectors are not a cover", chosen))
                    break
            if has_horn_seed:
                break
        if has_horn_seed != (cover_opt <= k):
            raise AssertionError((trial, sets, k, cover_opt, has_horn_seed))
        clone_checks += 1

    # 100 random Horn systems where the primal-dual result is checked against
    # brute-force optimum and an independently enumerated sigma.
    primal_dual_checks = []
    for trial in range(100):
        n = rng.randint(2, 8)
        premises = [frozenset(c) for k in range(n + 1)
                    for c in itertools.combinations(range(n), k)]
        rules = [(rng.choice(premises), rng.randrange(n))
                 for _ in range(rng.randint(0, 2 * n + 4))]
        H = HornSystem(n, rules)
        weights = {v: Fraction(rng.randint(1, 12), rng.randint(1, 6)) for v in range(n)}
        result = primal_dual_generator(H, weights)
        if not verify_primal_dual_certificate(H, weights, result):
            raise AssertionError((trial, "invalid primal-dual certificate", result))
        optimum = brute_optimum(H, weights)
        minimal = minimal_stopping_sets(H)
        sigma = max((len(S) for S in minimal), default=0)
        if result.cost > sigma * optimum:
            raise AssertionError((trial, result.cost, sigma, optimum, minimal))
        if result.sigma_upper_bound < sigma:
            raise AssertionError((trial, result.sigma_upper_bound, sigma, minimal))
        if result.cost > result.sigma_upper_bound * optimum:
            raise AssertionError((trial, result.cost, result.sigma_upper_bound, optimum))
        primal_dual_checks.append({"n": n, "cost": str(result.cost),
                                   "dual_bound": str(result.dual_value),
                                   "optimum": str(optimum), "sigma": sigma,
                                   "sigma_upper_bound": result.sigma_upper_bound,
                                   "max_obstruction_seen": result.max_obstruction_seen,
                                   "nodes": result.nodes})

    # Robustness scaling on a long directed cycle.
    n = 1000
    rules = [({i}, (i + 1) % n) for i in range(n)]
    H = HornSystem(n, rules)
    t0 = time.perf_counter()
    robust = minimum_cardinality_robust_generator(H, r=1)
    robust_seconds = time.perf_counter() - t0
    if robust.cardinality != 2 or not H.closure(robust.seed) == frozenset(range(n)):
        raise AssertionError((robust, "bad robust cycle solution"))

    output = {
        "network_access": False,
        "seed": 20261207,
        "set_cover_reduction_instances": len(set_cover_checks),
        "set_cover_reduction_all_passed": True,
        "set_cover_examples": set_cover_checks[:10],
        "unweighted_clone_reduction_instances": clone_checks,
        "unweighted_clone_reduction_all_passed": True,
        "primal_dual_instances": len(primal_dual_checks),
        "primal_dual_all_certificates_verified": True,
        "primal_dual_all_sigma_bounds_verified": True,
        "primal_dual_maximum_observed_ratio": max((float(Fraction(x["cost"]) / Fraction(x["optimum"])) for x in primal_dual_checks if Fraction(x["optimum"]) > 0), default=1.0),
        "primal_dual_examples": primal_dual_checks[:10],
        "robust_cycle": {"n": n, "r": 1, "seed": sorted(robust.seed),
                         "cardinality": robust.cardinality, "nodes": robust.nodes,
                         "obstructions": robust.obstruction_count,
                         "seconds": robust_seconds},
        "seconds_total": time.perf_counter() - start,
    }
    path = ROOT / "results" / "set_cover_primal_dual_experiments.json"
    path.write_text(json.dumps(output, indent=2))
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
