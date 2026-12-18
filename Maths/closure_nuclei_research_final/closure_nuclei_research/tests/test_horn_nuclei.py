import itertools
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from horn_nuclei import (HornSystem, Rule, decompose_into_terminal_nuclei,
    factor_minimal_generators, factor_statistics, factorized_generator_polynomial,
    robust_local_transversals, independent_failure_reliability,
    random_factorized_minimal_generator, minimal_stopping_certificate,
    verify_minimal_stopping_certificate)


def brute_min_generators(H):
    n = H.n
    out=[]
    for k in range(n+1):
        for c in itertools.combinations(range(n), k):
            B=frozenset(c)
            if H.closure(B)==frozenset(range(n)) and not any(T <= B for T in out):
                out.append(B)
    return tuple(out)

class TestHornNuclei(unittest.TestCase):
    def test_tautological_rules_do_not_create_artificial_sccs(self):
        # {0}->0 is a tautology. It must not create a spurious 0->0 dependency
        # that merges a variable irrelevant to every minimal stopping set.
        H=HornSystem(2,[({1},0),({0},0),({0,1},1)])
        dec,factors=factor_minimal_generators(H)
        blockers={S for _,obs,_ in factors for S in obs}
        self.assertEqual(blockers,{frozenset({1})})
        self.assertEqual({v for b,_,_ in factors for v in b},{1})
        self.assertIn(0,dec.irrelevant)

    def test_stopping_family_is_union_closed_but_not_upward_closed(self):
        H=HornSystem(3,[({2},0),({1},0)])
        self.assertTrue(H.stopping({1}))
        self.assertTrue(H.stopping({2}))
        self.assertTrue(H.stopping({1,2}))
        # Adding 0 is not guaranteed to preserve stopping: its two rules must
        # each still meet the chosen set.
        self.assertFalse(H.stopping({0,1}))

    def test_hyperreachability_characterizes_minimal_stopping_sets(self):
        # Two disjoint minimal obstructions {0,1} and {2,3}. Their union is
        # stopping but not minimal; no single deletion from the union is
        # stopping, so checking only S\{v} is insufficient.
        H=HornSystem(4,[({0},1),({1},0),({2},3),({3},2)])
        self.assertTrue(H.stopping({0,1,2,3}))
        for v in range(4):
            self.assertFalse(H.stopping(set(range(4))-{v}))
        self.assertIsNone(minimal_stopping_certificate(H,{0,1,2,3}))
        for S in (frozenset({0,1}),frozenset({2,3})): 
            cert=minimal_stopping_certificate(H,S)
            self.assertIsNotNone(cert)
            self.assertTrue(verify_minimal_stopping_certificate(H,S,cert))

    def test_minimality_certificate_rejects_tampering(self):
        H=HornSystem(2,[({0},1),({1},0)])
        cert=minimal_stopping_certificate(H,{0,1})
        self.assertTrue(verify_minimal_stopping_certificate(H,{0,1},cert))
        bad={"set":frozenset({0,1}),"orders":dict(cert["orders"])}
        bad["orders"][0]=tuple()
        self.assertFalse(verify_minimal_stopping_certificate(H,{0,1},bad))

    def test_seed_example(self):
        H=HornSystem(2,[({0},1),({1},0)])
        dec,factors=factor_minimal_generators(H)
        self.assertEqual(len(factors),1)
        self.assertEqual(set(factors[0][2]), {frozenset({0}),frozenset({1})})

    def test_obstruction_components_refine_one_large_scc(self):
        # The raw dependency digraph is strongly connected on all four variables,
        # but the only minimal stopping sets are the disjoint pairs {0,1},{2,3}.
        H=HornSystem(4,[({0,2},1),({1},0),({0,2},3),({3},2)])
        dec,factors=factor_minimal_generators(H)
        self.assertEqual(len(dec.blocks),1)
        self.assertEqual(dec.blocks[0].vertices,frozenset({0,1,2,3}))
        self.assertEqual({b for b,_,_ in factors},{frozenset({0,1}),frozenset({2,3})})
        self.assertEqual(len(list(__import__('itertools').product(*[f[2] for f in factors]))),4)

    def test_fact_reduction_cycle_family(self):
        m=5
        rules=[]
        for i in range(m):
            j=(i-1)%m
            a,b,q=3*i,3*i+1,3*i+2
            rules += [( {a}, b), ({b}, a), (set(), q), ({a},q), ({q-3+0 if i else 3*(m-1)+2,b},a)]
        H=HornSystem(3*m,rules)
        dec,factors=factor_minimal_generators(H)
        self.assertEqual(len(dec.blocks),m)
        self.assertEqual([len(x[2]) for x in factors],[2]*m)
        self.assertEqual(factor_statistics(factors)['total_minimal_generators'],2**m)

    def test_random_differential(self):
        rng=random.Random(7412)
        for n in range(1,8):
            for t in range(80):
                rules=[]
                for q in range(n):
                    for _ in range(rng.randrange(0,4)):
                        p={v for v in range(n) if rng.random()<0.28}
                        rules.append((p,q))
                H=HornSystem(n,rules)
                brute_stops=H.all_minimal_stopping_sets(max_vertices=8)
                dec,factors=factor_minimal_generators(H,max_block_size=8)
                local_sets=[]
                for block,obs,gens in factors:
                    for S in obs:
                        local_sets.append((block,S))
                        self.assertTrue(S in brute_stops)
                # Every global minimal stopping set occurs in exactly one terminal block.
                for S in brute_stops:
                    containing=[b for b,_,_ in factors if S <= b]
                    self.assertEqual(len(containing),1,(n,rules,S,dec))
                    b=containing[0]
                    local_obs=next(obs for bb,obs,_ in factors if bb==b)
                    self.assertIn(S,local_obs)
                # The product family equals brute-force minimal generators.
                generated={frozenset().union(*choice) if choice else frozenset() for choice in itertools.product(*[f[2] for f in factors])}
                self.assertEqual(generated,set(brute_min_generators(H)),(n,rules,dec,factors))

    def test_random_weighted_stats(self):
        rng=random.Random(810)
        for n in range(1,8):
            for _ in range(30):
                rules=[]
                for q in range(n):
                    for z in range(rng.randrange(0,3)):
                        rules.append(({v for v in range(n) if rng.random()<0.35},q))
                H=HornSystem(n,rules)
                dec,factors=factor_minimal_generators(H,max_block_size=8)
                weights={v:rng.randrange(1,8) for v in range(n)}
                stats=factor_statistics(factors,weights)
                allg=brute_min_generators(H)
                if not allg:
                    self.assertEqual(stats['total_minimal_generators'],0)
                    continue
                costs={B:sum(weights[v] for v in B) for B in allg}
                opt=min(costs.values())
                self.assertEqual(stats['minimum_cost'],opt)
                self.assertEqual(stats['optimal_generators'],sum(c==opt for c in costs.values()))
                self.assertEqual(stats['total_minimal_generators'],len(allg))

    def test_robust_seed_criterion(self):
        obs=[frozenset({0,1}),frozenset({1,2})]
        seeds=robust_local_transversals(obs,[0,1,2],r=1)
        # Need at least 2 selected vertices in each obstruction: only {0,1,2} works.
        self.assertEqual(seeds,(frozenset({0,1,2}),))
        self.assertEqual(robust_local_transversals([frozenset({0})],[0],r=1),())

    def test_reliability_exact(self):
        obs=[frozenset({0,1}),frozenset({1,2})]
        # Seed {0,1,2}; survives iff 1 survives OR (0 and 2 survive).
        p=independent_failure_reliability({0,1,2},obs,{0:Fraction(1,2),1:Fraction(1,2),2:Fraction(1,2)})
        self.assertEqual(p,Fraction(5,8))

    def test_polynomial(self):
        H=HornSystem(4,[({0},1),({1},0),({2},3),({3},2)])
        _,factors=factor_minimal_generators(H)
        poly=factorized_generator_polynomial(factors)
        # Two independent choices in two two-element blocks: four seeds, all size 2.
        self.assertEqual(poly,{Fraction(2):4})

if __name__=='__main__':
    unittest.main(verbosity=2)
