"""Differential validation and scaling test for terminal-nucleus factorization.

No network access. The random instances are checked against global exhaustive
enumeration of all seed subsets. The large family has 2**k global minimal
seeds, represented as k local factors.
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
from closure_nuclei_research.src.horn_nucleus_factorization import (
    factor_minimal_generators_by_nuclei,
    verify_factorization,
)


def global_minimal_generators(system: HornSystem):
    universe = frozenset(range(system.n))
    out = set()
    for mask in range(1 << system.n):
        seed = frozenset(v for v in range(system.n) if (mask >> v) & 1)
        if system.closure(seed) != universe:
            continue
        if all(system.closure(seed - {v}) != universe for v in seed):
            out.add(seed)
    return out


def run_random_differential(seed=20261207):
    rng = random.Random(seed)
    instances = 0
    global_generators_compared = 0
    optimum_compared = 0
    for n in range(1, 9):
        all_premises = [frozenset(c) for k in range(n + 1)
                        for c in itertools.combinations(range(n), k)]
        for _ in range(25):
            rules = [(rng.choice(all_premises), rng.randrange(n))
                     for _j in range(rng.randint(0, 2 * n + 2))]
            system = HornSystem(n, rules)
            weights = {v: Fraction(rng.randint(1, 11), rng.randint(1, 7))
                       for v in range(n)}
            factorization = factor_minimal_generators_by_nuclei(
                system, max_nucleus_size=12
            )
            if not verify_factorization(system, factorization):
                raise AssertionError(("factorization certificate", n, rules))
            brute = global_minimal_generators(system)
            product = {frozenset()}
            for factor in factorization.factors:
                product = {A | B for A in product for B in factor.generators}
            if product != brute:
                raise AssertionError(("generator family mismatch", n, rules, product, brute))
            chosen, cost = factorization.minimum_weight_generator(weights)
            brute_cost = min(
                (sum((weights[v] for v in B), Fraction(0)) for B in brute),
                default=Fraction(0),
            )
            if cost != brute_cost or system.closure(chosen) != frozenset(range(n)):
                raise AssertionError(("weighted optimum mismatch", n, rules, cost, brute_cost))
            instances += 1
            global_generators_compared += len(brute)
            optimum_compared += 1
    return {
        "instances": instances,
        "global_generator_families_exactly_compared": instances,
        "global_minimal_generators_compared": global_generators_compared,
        "weighted_optima_compared": optimum_compared,
        "all_passed": True,
    }


def run_large_product(blocks=1000):
    rules = []
    for i in range(blocks):
        a, b = 2 * i, 2 * i + 1
        rules.extend([({a}, b), ({b}, a)])
    system = HornSystem(2 * blocks, rules)
    start = time.perf_counter()
    factorization = factor_minimal_generators_by_nuclei(system, max_nucleus_size=2)
    elapsed = time.perf_counter() - start
    stats = factorization.statistics()
    expected_count = 2 ** blocks
    if (len(factorization.factors) != blocks
            or factorization.local_subsets_examined != 4 * blocks
            or factorization.total_minimal_generators != expected_count
            or stats["minimum_cost"] != Fraction(blocks)
            or stats["optimal_generators"] != expected_count):
        raise AssertionError("large product family check failed")
    return {
        "independent_blocks": blocks,
        "variables": 2 * blocks,
        "rules": 2 * blocks,
        "terminal_nuclei": len(factorization.factors),
        "max_nucleus_size": factorization.max_nucleus_size,
        "local_subsets_examined": factorization.local_subsets_examined,
        "global_minimal_generator_count": str(expected_count),
        "global_minimal_generator_count_digits": len(str(expected_count)),
        "minimum_unit_weight_cost": str(stats["minimum_cost"]),
        "number_of_optimal_generators": str(stats["optimal_generators"]),
        "seconds": elapsed,
        "all_passed": True,
    }


def main():
    results = {
        "network_access": False,
        "seed": 20261207,
        "random_differential": run_random_differential(),
        "large_product": run_large_product(1000),
    }
    out = ROOT / "results" / "terminal_nucleus_factorization.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
