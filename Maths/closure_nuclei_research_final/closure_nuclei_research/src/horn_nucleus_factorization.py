"""Exact generator factorization by recursive terminal Horn nuclei.

This module avoids enumerating minimal stopping sets.  It recursively removes
facts and splits the remaining variables by dependency SCCs, then enumerates
only minimal generators inside each terminal block.

The global family of inclusion-minimal generators is the Cartesian product
of the local families.  Consequently weighted optimization, exact counting,
optimal-solution counting, marginals, and cost polynomials factor exactly.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from typing import Any, Iterable, Mapping, Optional, Tuple

from .horn_nuclei import HornSystem, Decomposition, decompose_into_terminal_nuclei


def _as_fraction(value: Any) -> Fraction:
    if isinstance(value, Fraction):
        return value
    if isinstance(value, float):
        return Fraction(str(value))
    return Fraction(value)


@dataclass(frozen=True)
class NucleusFactor:
    """One terminal nucleus and all its inclusion-minimal local generators."""
    vertices: frozenset[int]
    generators: Tuple[frozenset[int], ...]


@dataclass(frozen=True)
class NucleusFactorization:
    decomposition: Decomposition
    factors: Tuple[NucleusFactor, ...]
    max_nucleus_size: int
    local_subsets_examined: int

    @property
    def total_minimal_generators(self) -> int:
        total = 1
        for factor in self.factors:
            total *= len(factor.generators)
        return total

    def minimum_weight_generator(
        self, weights: Optional[Mapping[int, Any]] = None
    ) -> tuple[frozenset[int], Fraction]:
        weights = weights or {}
        if any(_as_fraction(weights.get(v, 1)) <= 0
               for factor in self.factors for v in factor.vertices):
            raise ValueError("weights must be strictly positive")
        seed: set[int] = set()
        cost = Fraction(0)
        for factor in self.factors:
            local_costs = [
                sum((_as_fraction(weights.get(v, 1)) for v in B), Fraction(0))
                for B in factor.generators
            ]
            best = min(local_costs)
            # Deterministic tie break for reproducibility.
            candidates = [B for B, c in zip(factor.generators, local_costs) if c == best]
            chosen = min(candidates, key=lambda B: (len(B), tuple(sorted(B))))
            seed.update(chosen)
            cost += best
        return frozenset(seed), cost

    def statistics(
        self, weights: Optional[Mapping[int, Any]] = None
    ) -> dict:
        weights = weights or {}
        if any(_as_fraction(weights.get(v, 1)) <= 0
               for factor in self.factors for v in factor.vertices):
            raise ValueError("weights must be strictly positive")
        total = self.total_minimal_generators
        total_optimal = 1
        minimum_cost = Fraction(0)
        marginals = {}
        factor_cost_polynomials = []
        for factor in self.factors:
            costs = [
                sum((_as_fraction(weights.get(v, 1)) for v in B), Fraction(0))
                for B in factor.generators
            ]
            local_min = min(costs)
            minimum_cost += local_min
            local_opt = [B for B, c in zip(factor.generators, costs) if c == local_min]
            total_optimal *= len(local_opt)
            for v in factor.vertices:
                marginals[v] = {
                    "uniform_all": Fraction(sum(v in B for B in factor.generators), len(factor.generators)),
                    "uniform_optimal": Fraction(sum(v in B for B in local_opt), len(local_opt)),
                    "count_all_local": sum(v in B for B in factor.generators),
                    "count_optimal_local": sum(v in B for B in local_opt),
                }
            poly = {}
            for c in costs:
                poly[c] = poly.get(c, 0) + 1
            factor_cost_polynomials.append(poly)

        # Multiply local generating polynomials without enumerating global seeds.
        global_poly = {Fraction(0): 1}
        for poly in factor_cost_polynomials:
            nxt = {}
            for c0, count0 in global_poly.items():
                for c1, count1 in poly.items():
                    nxt[c0 + c1] = nxt.get(c0 + c1, 0) + count0 * count1
            global_poly = nxt

        return {
            "total_minimal_generators": total,
            "minimum_cost": minimum_cost,
            "optimal_generators": total_optimal,
            "marginals": marginals,
            "global_cost_polynomial": global_poly,
            "irrelevant_variables": self.decomposition.irrelevant,
            "max_nucleus_size": self.max_nucleus_size,
        }


def factor_minimal_generators_by_nuclei(
    system: HornSystem,
    *,
    max_nucleus_size: int = 24,
) -> NucleusFactorization:
    """Enumerate all minimal generators locally, never globally or by obstructions.

    If the largest recursively terminal SCC has size kappa, this uses at most
    sum_C 2**|C| local candidate subsets.  The family of global minimal
    generators is the product of the local families.
    """
    if max_nucleus_size < 0:
        raise ValueError("max_nucleus_size must be nonnegative")
    decomposition = decompose_into_terminal_nuclei(system)
    factors = []
    examined = 0

    for block in decomposition.blocks:
        vertices = tuple(sorted(block.vertices))
        k = len(vertices)
        if k > max_nucleus_size:
            raise ValueError(
                f"terminal nucleus size {k} exceeds limit {max_nucleus_size}"
            )
        to_local = {v: i for i, v in enumerate(vertices)}
        local_rules = []
        for rule in block.rules:
            premise = {to_local[v] for v in rule.premise if v in to_local}
            local_rules.append((premise, to_local[rule.head]))
        local = HornSystem(k, local_rules)
        universe = frozenset(range(k))
        local_generators = []

        for size in range(k + 1):
            for subset in combinations(range(k), size):
                examined += 1
                seed = frozenset(subset)
                if local.closure(seed) != universe:
                    continue
                # For a monotone closure, inclusion-minimality is equivalent
                # to every single-element deletion destroying generation.
                minimal = True
                for v in seed:
                    if local.closure(seed - {v}) == universe:
                        minimal = False
                        break
                if minimal:
                    local_generators.append(frozenset(vertices[i] for i in seed))

        if not local_generators:
            raise AssertionError("every finite Horn system has at least one generator")
        factors.append(NucleusFactor(block.vertices, tuple(local_generators)))

    max_size = max((len(f.vertices) for f in factors), default=0)
    return NucleusFactorization(
        decomposition=decomposition,
        factors=tuple(factors),
        max_nucleus_size=max_size,
        local_subsets_examined=examined,
    )


def verify_factorization(
    system: HornSystem,
    factorization: NucleusFactorization,
) -> bool:
    """Verify local generators and the structural coverage certificate.

    This checks every reported local generator against the original system
    projected to that nucleus, verifies inclusion-minimality, verifies that
    blocks are disjoint, and checks that all variables are either blocked or
    classified irrelevant.  The theorem that every global minimal obstruction
    belongs to one terminal block supplies the product conclusion.
    """
    expected_decomposition = decompose_into_terminal_nuclei(system)
    if factorization.decomposition != expected_decomposition:
        return False
    expected_blocks = {b.vertices for b in expected_decomposition.blocks}
    if {f.vertices for f in factorization.factors} != expected_blocks:
        return False

    seen: set[int] = set()
    for factor in factorization.factors:
        if seen & set(factor.vertices):
            return False
        seen.update(factor.vertices)
        U = set(factor.vertices)
        local_rules = [
            (set(r.premise) & U, r.head)
            for r in system.rules if r.head in U
        ]
        local = HornSystem(system.n, local_rules)
        reported = set(factor.generators)
        if len(reported) != len(factor.generators):
            return False
        for B in reported:
            if not B <= factor.vertices:
                return False
            if local.closure(B, U) != frozenset(U):
                return False
            for v in B:
                if local.closure(B - {v}, U) == frozenset(U):
                    return False

        # Completeness check: enumerate all local subsets and independently
        # reconstruct the full family of local minimal generators.
        expected = set()
        ordered = sorted(U)
        for size in range(len(ordered) + 1):
            for subset in combinations(ordered, size):
                B = frozenset(subset)
                if local.closure(B, U) != frozenset(U):
                    continue
                if all(local.closure(B - {v}, U) != frozenset(U) for v in B):
                    expected.add(B)
        if reported != expected:
            return False

    if seen | set(factorization.decomposition.irrelevant) != set(range(system.n)):
        return False
    if seen & set(factorization.decomposition.irrelevant):
        return False
    return True

@dataclass(frozen=True)
class BudgetedReliabilityResult:
    seed: frozenset[int]
    cost: int
    reliability: Fraction
    max_nucleus_size: int
    local_seed_options: int
    local_failure_states: int
    dp_transitions: int = 0


def budgeted_reliability_by_nuclei(
    system: HornSystem,
    budget: int,
    *,
    costs: Optional[Mapping[int, int]] = None,
    failure_probabilities: Optional[Mapping[int, Any]] = None,
    max_nucleus_size: int = 18,
) -> BudgetedReliabilityResult:
    """Maximize exact reconstruction probability under independent failures.

    This optimizer does not enumerate minimal stopping sets or minimal seeds.
    It enumerates all seed choices only inside each terminal nucleus, computes
    the local reliability directly from the Horn closure, and combines nuclei
    by a budget dynamic program.

    Costs are positive integers and probabilities are exact Fractions. The
    success events of different nuclei are independent because they use
    disjoint seed variables and failures are assumed independent.
    """
    if budget < 0:
        raise ValueError("budget must be nonnegative")
    costs = costs or {}
    failures = failure_probabilities or {}
    cost_map = {}
    for v in range(system.n):
        raw_cost = _as_fraction(costs.get(v, 1))
        if raw_cost.denominator != 1 or raw_cost <= 0:
            raise ValueError("inspection costs must be positive integers")
        cost_map[v] = raw_cost.numerator
    q = {v: _as_fraction(failures.get(v, 0)) for v in range(system.n)}
    if any(p < 0 or p > 1 for p in q.values()):
        raise ValueError("failure probabilities must lie in [0,1]")

    decomposition = decompose_into_terminal_nuclei(system)
    # DP maps exact used budget to (best reliability, selected-variable bitmask).
    # Integer bitmasks avoid copying/sorting long frozensets on every transition.
    dp: dict[int, tuple[Fraction, int]] = {0: (Fraction(1), 0)}
    max_block = 0
    options_count = 0
    failure_states = 0
    dp_transitions = 0

    for block in decomposition.blocks:
        vertices = tuple(sorted(block.vertices))
        k = len(vertices)
        max_block = max(max_block, k)
        if k > max_nucleus_size:
            raise ValueError(
                f"terminal nucleus size {k} exceeds limit {max_nucleus_size}"
            )
        to_local = {v: i for i, v in enumerate(vertices)}
        local_rules = []
        for rule in block.rules:
            premise = {to_local[v] for v in rule.premise if v in to_local}
            local_rules.append((premise, to_local[rule.head]))
        local = HornSystem(k, local_rules)
        universe = frozenset(range(k))
        local_options: list[tuple[int, Fraction, int]] = []

        for mask in range(1 << k):
            selected_local = frozenset(i for i in range(k) if (mask >> i) & 1)
            selected_global_mask = sum(1 << vertices[i] for i in selected_local)
            c = sum(cost_map[vertices[i]] for i in selected_local)
            if c > budget:
                continue
            options_count += 1
            reliability = Fraction(0)
            # Enumerate exactly which selected variables fail.
            for failed_mask in range(1 << len(selected_local)):
                failed_local = frozenset(
                    v for j, v in enumerate(sorted(selected_local))
                    if (failed_mask >> j) & 1
                )
                probability = Fraction(1)
                for i in selected_local:
                    v = vertices[i]
                    probability *= q[v] if i in failed_local else (1 - q[v])
                failure_states += 1
                surviving = selected_local - failed_local
                if local.closure(surviving) == universe:
                    reliability += probability
            local_options.append((c, reliability, selected_global_mask))

        new_dp: dict[int, tuple[Fraction, int]] = {}
        for old_cost, (old_rel, old_seed_mask) in dp.items():
            for option_cost, option_rel, option_seed_mask in local_options:
                total_cost = old_cost + option_cost
                if total_cost > budget:
                    continue
                dp_transitions += 1
                candidate_rel = old_rel * option_rel
                incumbent = new_dp.get(total_cost)
                if incumbent is None or candidate_rel > incumbent[0]:
                    new_dp[total_cost] = (candidate_rel, old_seed_mask | option_seed_mask)
        dp = new_dp

    if not dp:
        # With no nuclei, the empty seed succeeds with probability one.
        return BudgetedReliabilityResult(
            frozenset(), 0, Fraction(1), max_block, options_count, failure_states, dp_transitions
        )
    best_cost, (best_rel, best_seed_mask) = min(
        dp.items(), key=lambda item: (-item[1][0], item[0])
    )
    best_seed = frozenset(v for v in range(system.n) if (best_seed_mask >> v) & 1)
    return BudgetedReliabilityResult(
        best_seed, best_cost, best_rel, max_block, options_count, failure_states, dp_transitions
    )
