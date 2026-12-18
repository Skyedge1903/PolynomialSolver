import itertools
import random
import sys
import unittest
from fractions import Fraction

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from closure_nuclei_research.src.horn_nuclei import HornSystem
from closure_nuclei_research.src.horn_seed_search import (
    maximal_proper_closed_extension,
    extract_minimal_stopping_set,
    verify_obstruction_oracle,
    minimum_weight_generator,
    minimum_cardinality_robust_generator,
    is_r_robust_generator,
    primal_dual_generator,
    verify_primal_dual_certificate,
    largest_dependency_scc_size,
)
from closure_nuclei_research.src.horn_nucleus_factorization import (
    factor_minimal_generators_by_nuclei, verify_factorization,
)
from closure_nuclei_research.src.horn_nucleus_factorization import budgeted_reliability_by_nuclei


def brute_min_generator(sys, weights):
    best = None
    best_cost = None
    for mask in range(1 << sys.n):
        B = {i for i in range(sys.n) if (mask >> i) & 1}
        if sys.closure(B) == frozenset(range(sys.n)):
            cost = sum((Fraction(weights[i]) for i in B), Fraction(0))
            if best_cost is None or cost < best_cost:
                best, best_cost = frozenset(B), cost
    return best, best_cost


class TestHornSeedSearch(unittest.TestCase):
    def test_extracts_minimal_obstruction_example(self):
        H = HornSystem(4, [({0, 2}, 1), ({1}, 0), ({0, 2}, 3), ({3}, 2)])
        for B in [set(), {0}, {1}, {2}, {3}, {0, 2}]:
            if H.closure(B) != frozenset(range(H.n)):
                S = extract_minimal_stopping_set(H, B)
                self.assertIsNotNone(S)
                self.assertTrue(verify_obstruction_oracle(H, B, S))
                self.assertTrue(S.isdisjoint(H.closure(B)))

    def test_maximal_proper_closed_extension(self):
        H = HornSystem(5, [({0}, 1), ({1, 2}, 3), ({4}, 2)])
        C = H.closure({0})
        if len(C) < H.n:
            Cstar = maximal_proper_closed_extension(H, C)
            self.assertEqual(H.closure(Cstar), Cstar)
            self.assertLess(len(Cstar), H.n)
            for v in set(range(H.n)) - set(Cstar):
                self.assertEqual(H.closure(set(Cstar) | {v}), frozenset(range(H.n)))

    def test_oracle_against_exhaustive_minimality_random(self):
        rng = random.Random(81273)
        for n in range(1, 8):
            all_premises = [frozenset(c) for k in range(n + 1)
                            for c in itertools.combinations(range(n), k)]
            for _ in range(80):
                rules = []
                for _j in range(rng.randint(0, 2 * n + 2)):
                    q = rng.randrange(n)
                    p = rng.choice(all_premises)
                    rules.append((p, q))
                H = HornSystem(n, rules)
                B = {v for v in range(n) if rng.random() < 0.25}
                if H.closure(B) == frozenset(range(n)):
                    self.assertIsNone(extract_minimal_stopping_set(H, B))
                    continue
                S = extract_minimal_stopping_set(H, B)
                self.assertIsNotNone(S)
                self.assertTrue(verify_obstruction_oracle(H, B, S))
                # Exhaustively verify inclusion-minimality, not only one-point deletion.
                for k in range(1, len(S)):
                    for T in itertools.combinations(S, k):
                        self.assertFalse(H.stopping(T))

    def test_weighted_solver_against_bruteforce_random(self):
        rng = random.Random(50119)
        for n in range(1, 9):
            all_premises = [frozenset(c) for k in range(n + 1)
                            for c in itertools.combinations(range(n), k)]
            for _ in range(60):
                rules = []
                for _j in range(rng.randint(0, 2 * n + 3)):
                    q = rng.randrange(n)
                    p = rng.choice(all_premises)
                    rules.append((p, q))
                H = HornSystem(n, rules)
                weights = {v: rng.randint(1, 9) for v in range(n)}
                expected_seed, expected_cost = brute_min_generator(H, weights)
                result = minimum_weight_generator(H, weights, keep_certificate=True)
                self.assertEqual(result.cost, expected_cost, (n, rules, weights, result, expected_seed))
                self.assertEqual(H.closure(result.seed), frozenset(range(n)))
                self.assertLessEqual(result.cost, result.greedy_cost)


    def test_robust_solver_against_global_bruteforce(self):
        rng = random.Random(331947)
        for n in range(1, 8):
            all_premises = [frozenset(c) for k in range(n + 1)
                            for c in itertools.combinations(range(n), k)]
            for _ in range(35):
                rules = []
                for _j in range(rng.randint(0, 2 * n + 2)):
                    rules.append((rng.choice(all_premises), rng.randrange(n)))
                H = HornSystem(n, rules)
                for r in (0, 1, 2):
                    brute = []
                    for k in range(n + 1):
                        for comb in itertools.combinations(range(n), k):
                            B = frozenset(comb)
                            if is_r_robust_generator(H, B, r):
                                brute.append(B)
                        if brute:
                            break
                    expected = min((len(B) for B in brute), default=None)
                    got = minimum_cardinality_robust_generator(H, r)
                    self.assertEqual(got.cardinality, expected, (n, rules, r, got, brute))
                    if got.seed is not None:
                        self.assertTrue(is_r_robust_generator(H, got.seed, r))

    def test_primal_dual_certificate_and_sigma_approximation(self):
        rng = random.Random(773901)
        for n in range(1, 8):
            all_premises = [frozenset(c) for k in range(n + 1)
                            for c in itertools.combinations(range(n), k)]
            for _ in range(20):
                rules = []
                for _j in range(rng.randint(0, 2 * n + 2)):
                    rules.append((rng.choice(all_premises), rng.randrange(n)))
                H = HornSystem(n, rules)
                weights = {v: Fraction(rng.randint(1, 9), rng.randint(1, 5))
                           for v in range(n)}
                result = primal_dual_generator(H, weights)
                self.assertTrue(verify_primal_dual_certificate(H, weights, result))
                # Independently determine sigma and the optimum on this tiny system.
                minimal = []
                for mask in range(1, 1 << n):
                    S = frozenset(v for v in range(n) if (mask >> v) & 1)
                    if H.stopping(S) and not any(T < S for T in minimal):
                        minimal = [T for T in minimal if not S < T]
                        minimal.append(S)
                sigma = max((len(S) for S in minimal), default=0)
                _seed, optimum = brute_min_generator(H, weights)
                self.assertLessEqual(result.cost, sigma * optimum)
                self.assertGreaterEqual(result.sigma_upper_bound, sigma)
                self.assertLessEqual(result.cost, result.sigma_upper_bound * optimum)
                self.assertEqual(H.closure(result.seed), frozenset(range(n)))

    def test_set_cover_reduction(self):
        rng = random.Random(928341)
        for _ in range(40):
            u = rng.randint(2, 7)
            m = rng.randint(2, 8)
            sets = []
            for j in range(m):
                S = {x for x in range(u) if rng.random() < 0.4}
                sets.append(S)
            # Ensure every universe element is covered.
            for x in range(u):
                if not any(x in S for S in sets):
                    sets[rng.randrange(m)].add(x)
            # A selected set variable covers its elements; once all elements
            # are known, all set variables can be derived.
            rules = []
            for j, S in enumerate(sets):
                set_var = u + j
                for x in S:
                    rules.append(({set_var}, x))
                rules.append((set(range(u)), set_var))
            H = HornSystem(u + m, rules)
            weights = {x: Fraction(m + 1) for x in range(u)}
            weights.update({u + j: Fraction(1) for j in range(m)})

            # Exact minimum set cover by direct subset enumeration.
            cover_opt = None
            for k in range(m + 1):
                if any(set().union(*(sets[j] for j in comb)) == set(range(u))
                       for comb in itertools.combinations(range(m), k)):
                    cover_opt = k
                    break
            result = minimum_weight_generator(H, weights)
            self.assertEqual(result.cost, Fraction(cover_opt))
            self.assertFalse(any(v < u for v in result.seed))
            # The minimal stopping sets are exactly element-stars:
            # {element x} union {set variables containing x}.
            expected = {
                frozenset({x} | {u + j for j, S in enumerate(sets) if x in S})
                for x in range(u)
            }
            actual = set()
            for mask in range(1, 1 << H.n):
                S = frozenset(v for v in range(H.n) if (mask >> v) & 1)
                if H.stopping(S) and not any(H.stopping(T) for k in range(1, len(S))
                                               for T in map(frozenset, itertools.combinations(S, k))):
                    actual.add(S)
            self.assertEqual(actual, expected)

    def test_unweighted_set_cover_clone_reduction(self):
        # Parameter-preserving reduction: M=k+1 clones per universe element.
        universe = {0, 1, 2, 3}
        sets = [{0, 1}, {1, 2}, {2, 3}, {0, 3}]
        k = 2
        M = k + 1
        m = len(sets)
        clone = lambda u, a: u * M + a
        selector = lambda j: len(universe) * M + j
        all_clones = {clone(u, a) for u in universe for a in range(M)}
        rules = []
        for j, S in enumerate(sets):
            for u in S:
                for a in range(M):
                    rules.append(({selector(j)}, clone(u, a)))
            rules.append((all_clones, selector(j)))
        H = HornSystem(len(universe) * M + m, rules)

        cover_exists = any(
            set().union(*(sets[j] for j in comb)) == universe
            for comb in itertools.combinations(range(m), k)
        )
        generator_exists = False
        for size in range(k + 1):
            for comb in itertools.combinations(range(H.n), size):
                if H.closure(comb) == frozenset(range(H.n)):
                    generator_exists = True
                    self.assertTrue(all(v >= len(universe) * M for v in comb))
                    break
            if generator_exists:
                break
        self.assertEqual(generator_exists, cover_exists)

    def test_scc_bound_discards_variables_forced_from_empty(self):
        H = HornSystem(5, [(set(), 0), ({0, 4}, 3), ({3}, 4), ({4}, 3), ({4}, 0)])
        # Raw dependencies would put 0,3,4 in one SCC, but 0 is a fact and
        # cannot belong to any stopping set.  The active SCC bound is 2.
        self.assertEqual(H.closure(()), frozenset({0}))
        self.assertEqual(largest_dependency_scc_size(H), 2)
        self.assertTrue(H.stopping({3, 4}))


    def test_terminal_nucleus_factorization_against_global_bruteforce(self):
        rng = random.Random(20261207)
        for n in range(1, 9):
            all_premises = [frozenset(c) for k in range(n + 1)
                            for c in itertools.combinations(range(n), k)]
            for _ in range(25):
                rules = [(rng.choice(all_premises), rng.randrange(n))
                         for _j in range(rng.randint(0, 2 * n + 2))]
                H = HornSystem(n, rules)
                weights = {v: Fraction(rng.randint(1, 9), rng.randint(1, 5))
                           for v in range(n)}
                fac = factor_minimal_generators_by_nuclei(H, max_nucleus_size=12)
                self.assertTrue(verify_factorization(H, fac))

                # Global inclusion-minimal generators by direct enumeration.
                brute = set()
                for mask in range(1 << n):
                    B = frozenset(v for v in range(n) if (mask >> v) & 1)
                    if H.closure(B) != frozenset(range(n)):
                        continue
                    if all(H.closure(B - {v}) != frozenset(range(n)) for v in B):
                        brute.add(B)

                # Cartesian product of local generator factors.
                product = {frozenset()}
                for factor in fac.factors:
                    product = {A | B for A in product for B in factor.generators}
                self.assertEqual(product, brute, (n, rules, fac, brute))

                # Weighted optimum is the sum of local optima.
                local_seed, local_cost = fac.minimum_weight_generator(weights)
                brute_seed, brute_cost = brute_min_generator(H, weights)
                self.assertEqual(local_cost, brute_cost)
                self.assertEqual(H.closure(local_seed), frozenset(range(n)))

    def test_many_small_nuclei_compress_exponential_generator_family(self):
        blocks = 150
        rules = []
        for i in range(blocks):
            a, b = 2 * i, 2 * i + 1
            rules.extend([({a}, b), ({b}, a)])
        H = HornSystem(2 * blocks, rules)
        fac = factor_minimal_generators_by_nuclei(H, max_nucleus_size=2)
        self.assertEqual(len(fac.factors), blocks)
        self.assertEqual(fac.max_nucleus_size, 2)
        self.assertEqual(fac.local_subsets_examined, 4 * blocks)
        self.assertEqual(fac.total_minimal_generators, 2 ** blocks)
        stats = fac.statistics()
        self.assertEqual(stats["minimum_cost"], Fraction(blocks))
        self.assertEqual(stats["optimal_generators"], 2 ** blocks)


    def test_budgeted_reliability_by_nuclei_against_global_bruteforce(self):
        rng = random.Random(7732026)

        def global_reliability(H, B, q):
            ordered = sorted(B)
            total = Fraction(0)
            for mask in range(1 << len(ordered)):
                failed = {v for i, v in enumerate(ordered) if (mask >> i) & 1}
                probability = Fraction(1)
                for v in ordered:
                    probability *= q[v] if v in failed else (1 - q[v])
                if H.closure(set(B) - failed) == frozenset(range(H.n)):
                    total += probability
            return total

        for n in range(1, 8):
            all_premises = [frozenset(c) for k in range(n + 1)
                            for c in itertools.combinations(range(n), k)]
            for _ in range(12):
                rules = [(rng.choice(all_premises), rng.randrange(n))
                         for _j in range(rng.randint(0, 2 * n + 2))]
                H = HornSystem(n, rules)
                costs = {v: rng.randint(1, 4) for v in range(n)}
                q = {v: Fraction(rng.randint(0, 4), 5) for v in range(n)}
                budget = rng.randint(0, sum(costs.values()))
                got = budgeted_reliability_by_nuclei(
                    H, budget, costs=costs, failure_probabilities=q, max_nucleus_size=10
                )
                best_rel = Fraction(-1)
                best_cost = None
                best_seed = None
                for mask in range(1 << n):
                    B = frozenset(v for v in range(n) if (mask >> v) & 1)
                    c = sum(costs[v] for v in B)
                    if c > budget:
                        continue
                    rel = global_reliability(H, B, q)
                    if (rel > best_rel or (rel == best_rel and
                            (best_cost is None or c < best_cost))):
                        best_rel, best_cost, best_seed = rel, c, B
                self.assertEqual(got.reliability, best_rel, (n, rules, costs, q, budget))
                self.assertEqual(got.cost, best_cost, (n, rules, costs, q, budget))
                self.assertEqual(got.seed, best_seed, (n, rules, costs, q, budget))

    def test_budgeted_reliability_large_pair_product(self):
        blocks = 20
        rules = []
        for i in range(blocks):
            a, b = 2 * i, 2 * i + 1
            rules.extend([({a}, b), ({b}, a)])
        H = HornSystem(2 * blocks, rules)
        q = {v: Fraction(1, 10) for v in range(H.n)}
        result = budgeted_reliability_by_nuclei(
            H, 30, failure_probabilities=q, max_nucleus_size=2
        )
        expected = Fraction(9, 10) ** 10 * Fraction(99, 100) ** 10
        self.assertEqual(result.cost, 30)
        self.assertEqual(result.reliability, expected)
        self.assertEqual(len(result.seed), 30)
        self.assertEqual(result.max_nucleus_size, 2)

    def test_fractional_weights(self):
        H = HornSystem(4, [({0}, 1), ({1}, 0), ({2}, 3), ({3}, 2)])
        weights = {0: Fraction(1, 3), 1: Fraction(1, 2), 2: Fraction(2, 5), 3: Fraction(3, 5)}
        result = minimum_weight_generator(H, weights)
        self.assertEqual(result.cost, Fraction(11, 15))
        self.assertEqual(len(result.seed), 2)


if __name__ == '__main__':
    unittest.main()
