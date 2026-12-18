"""Exact reliability design by terminal nuclei; no web or third-party access."""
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
from closure_nuclei_research.src.horn_nucleus_factorization import budgeted_reliability_by_nuclei


def global_reliability(system, seed, q):
    ordered = sorted(seed)
    total = Fraction(0)
    for mask in range(1 << len(ordered)):
        failed = {v for i, v in enumerate(ordered) if (mask >> i) & 1}
        p = Fraction(1)
        for v in ordered:
            p *= q[v] if v in failed else 1 - q[v]
        if system.closure(set(seed) - failed) == frozenset(range(system.n)):
            total += p
    return total


def random_differential(seed=20261207):
    rng = random.Random(seed)
    instances = 0
    for n in range(1, 8):
        premises = [frozenset(c) for size in range(n + 1)
                    for c in itertools.combinations(range(n), size)]
        for _ in range(12):
            rules = [(rng.choice(premises), rng.randrange(n))
                     for _j in range(rng.randint(0, 2 * n + 2))]
            system = HornSystem(n, rules)
            costs = {v: rng.randint(1, 4) for v in range(n)}
            q = {v: Fraction(rng.randint(0, 4), 5) for v in range(n)}
            budget = rng.randint(0, sum(costs.values()))
            got = budgeted_reliability_by_nuclei(
                system, budget, costs=costs, failure_probabilities=q,
                max_nucleus_size=10,
            )
            best_rel = Fraction(-1)
            best_cost = None
            for mask in range(1 << n):
                B = frozenset(v for v in range(n) if (mask >> v) & 1)
                c = sum(costs[v] for v in B)
                if c > budget:
                    continue
                rel = global_reliability(system, B, q)
                if rel > best_rel or (rel == best_rel and (best_cost is None or c < best_cost)):
                    best_rel, best_cost = rel, c
            if got.reliability != best_rel or got.cost != best_cost:
                raise AssertionError((n, rules, costs, q, budget, got, best_rel, best_cost))
            instances += 1
    return {"instances": instances, "all_exactly_matched_global_bruteforce": True}


def large_pair_product(blocks=1000):
    rules = []
    for i in range(blocks):
        a, b = 2 * i, 2 * i + 1
        rules.extend([({a}, b), ({b}, a)])
    system = HornSystem(2 * blocks, rules)
    q = {v: Fraction(1, 10) for v in range(system.n)}
    budget = 3 * blocks // 2
    start = time.perf_counter()
    result = budgeted_reliability_by_nuclei(
        system, budget, failure_probabilities=q, max_nucleus_size=2
    )
    seconds = time.perf_counter() - start
    expected = Fraction(9, 10) ** (blocks // 2) * Fraction(99, 100) ** (blocks // 2)
    if result.cost != budget or result.reliability != expected or len(result.seed) != budget:
        raise AssertionError((result, expected))
    return {
        "blocks": blocks,
        "variables": system.n,
        "rules": len(system.rules),
        "budget": budget,
        "max_nucleus_size": result.max_nucleus_size,
        "local_seed_options": result.local_seed_options,
        "local_failure_states": result.local_failure_states,
        "dp_transitions": result.dp_transitions,
        "selected_variables": len(result.seed),
        "exact_reliability": str(result.reliability),
        "reliability_numerator_digits": len(str(result.reliability.numerator)),
        "reliability_denominator_digits": len(str(result.reliability.denominator)),
        "seconds": seconds,
        "all_exactly_verified": True,
    }


def main():
    results = {
        "network_access": False,
        "seed": 20261207,
        "random_differential": random_differential(),
        "large_pair_product": large_pair_product(1000),
    }
    out = ROOT / "results" / "budgeted_reliability_by_nuclei.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
