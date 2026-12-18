"""Extended exact differential test for budgeted Horn reconstruction reliability.

No network access and no third-party dependencies.  Compares the factorized
nucleus-DP with direct global enumeration of every selected seed and every
independent failure pattern.
"""
from __future__ import annotations

import itertools
import json
import random
import sys
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))

from closure_nuclei_research.src.horn_nuclei import HornSystem
from closure_nuclei_research.src.horn_nucleus_factorization import budgeted_reliability_by_nuclei


def global_reliability(system: HornSystem, seed: frozenset[int], q: dict[int, Fraction]) -> Fraction:
    ordered = tuple(sorted(seed))
    total = Fraction(0)
    for mask in range(1 << len(ordered)):
        failed = {v for i, v in enumerate(ordered) if (mask >> i) & 1}
        probability = Fraction(1)
        for v in ordered:
            probability *= q[v] if v in failed else 1 - q[v]
        if system.closure(set(seed) - failed) == frozenset(range(system.n)):
            total += probability
    return total


def differential_random(seed: int = 7122026, repetitions_per_n: int = 25) -> dict:
    rng = random.Random(seed)
    checked = 0
    for n in range(1, 9):
        premises = [frozenset(c) for size in range(n + 1)
                    for c in itertools.combinations(range(n), size)]
        for _ in range(repetitions_per_n):
            rules = [(rng.choice(premises), rng.randrange(n))
                     for _ in range(rng.randint(0, 2 * n + 3))]
            system = HornSystem(n, rules)
            costs = {v: rng.randint(1, 5) for v in range(n)}
            failures = {v: Fraction(rng.randint(0, 5), 10) for v in range(n)}
            budget = rng.randint(0, sum(costs.values()))

            got = budgeted_reliability_by_nuclei(
                system, budget, costs=costs,
                failure_probabilities=failures, max_nucleus_size=10,
            )

            best_reliability = Fraction(-1)
            best_cost = None
            for mask in range(1 << n):
                candidate = frozenset(v for v in range(n) if (mask >> v) & 1)
                candidate_cost = sum(costs[v] for v in candidate)
                if candidate_cost > budget:
                    continue
                reliability = global_reliability(system, candidate, failures)
                if (reliability > best_reliability or
                    (reliability == best_reliability and
                     (best_cost is None or candidate_cost < best_cost))):
                    best_reliability = reliability
                    best_cost = candidate_cost

            if got.reliability != best_reliability or got.cost != best_cost:
                raise AssertionError({
                    "n": n, "rules": rules, "costs": costs,
                    "failures": failures, "budget": budget,
                    "factorized": (got.reliability, got.cost),
                    "global": (best_reliability, best_cost),
                })
            checked += 1
    return {
        "instances": checked,
        "n_range": [1, 8],
        "repetitions_per_n": repetitions_per_n,
        "all_exact_reliability_and_cost_matched_global_bruteforce": True,
    }


def large_pair_product(blocks: int = 1000, budget: int | None = None) -> dict:
    rules = []
    for i in range(blocks):
        a, b = 2 * i, 2 * i + 1
        rules.extend([({a}, b), ({b}, a)])
    system = HornSystem(2 * blocks, rules)
    failures = {v: Fraction(1, 10) for v in range(system.n)}
    if budget is None:
        budget = 3 * blocks // 2

    started = time.perf_counter()
    result = budgeted_reliability_by_nuclei(
        system, budget, failure_probabilities=failures,
        max_nucleus_size=2,
    )
    elapsed = time.perf_counter() - started

    expected = (Fraction(9, 10) ** (blocks // 2) *
                Fraction(99, 100) ** (blocks // 2))
    if result.cost != budget or result.reliability != expected:
        raise AssertionError((result.cost, result.reliability, budget, expected))

    occupancy = Counter(len(result.seed & {2 * i, 2 * i + 1}) for i in range(blocks))
    if occupancy != Counter({1: blocks // 2, 2: blocks // 2}):
        raise AssertionError(occupancy)

    return {
        "blocks": blocks,
        "variables": system.n,
        "rules": len(system.rules),
        "budget": budget,
        "max_terminal_nucleus_size": result.max_nucleus_size,
        "local_seed_options": result.local_seed_options,
        "local_failure_states": result.local_failure_states,
        "dp_transitions": result.dp_transitions,
        "selected_variables": len(result.seed),
        "pair_occupancy": {str(k): v for k, v in sorted(occupancy.items())},
        "exact_reliability": str(result.reliability),
        "reliability_float": float(result.reliability),
        "numerator_digits": len(str(result.reliability.numerator)),
        "denominator_digits": len(str(result.reliability.denominator)),
        "seconds": elapsed,
        "exact_formula_verified": True,
    }


def main() -> None:
    report = {
        "network_access": False,
        "random_seed": 7122026,
        "extended_differential": differential_random(),
        "large_pair_product": large_pair_product(),
    }
    out = ROOT / "results" / "budgeted_reliability_extended.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
