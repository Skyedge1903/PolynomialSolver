import itertools, random, sys, unittest
from fractions import Fraction
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from horn_nuclei import HornSystem, factor_minimal_generators, factor_minimal_generators, robust_local_transversals
from horn_reliability import local_reliability, optimize_reliability_under_budget, robust_factorized_seeds


def brute_min_seeds(H):
    out=[]
    for k in range(H.n+1):
        for c in itertools.combinations(range(H.n),k):
            B=frozenset(c)
            if H.closure(B)==frozenset(range(H.n)) and not any(S<=B for S in out): out.append(B)
    return tuple(out)

def brute_budget(H,budget,costs,fail):
    _,fac=factor_minimal_generators(H,max_block_size=12)
    blockers=[S for _,obs,_ in fac for S in obs]
    best=(Fraction(-1),None,None)
    for k in range(H.n+1):
        for c in itertools.combinations(range(H.n),k):
            B=frozenset(c); cost=sum(costs.get(v,1) for v in B)
            if cost>budget: continue
            rel=local_reliability(B,blockers,fail)
            if rel>best[0] or (rel==best[0] and (best[1] is None or cost<best[1])):
                best=(rel,cost,B)
    return best

class TestReliability(unittest.TestCase):
    def test_exact_example(self):
        H=HornSystem(3,[({0,1},2),({1,2},0),({0,2},1)])
        # The three pair obstructions require at least two variables to survive.
        _,f=factor_minimal_generators(H)
        obs=[S for _,o,_ in f for S in o]
        self.assertEqual(set(obs),{frozenset({0,1}),frozenset({0,2}),frozenset({1,2})})
        r=local_reliability({0,1,2},obs,{0:Fraction(1,2),1:Fraction(1,2),2:Fraction(1,2)})
        self.assertEqual(r,Fraction(1,2))

    def test_budget_optimizer_against_global_bruteforce(self):
        rng=random.Random(92031)
        checked=0
        for n in range(2,7):
            for _ in range(35):
                rules=[]
                for q in range(n):
                    for __ in range(rng.randrange(1,3)):
                        p={v for v in range(n) if rng.random()<0.45}
                        if not p: p={rng.randrange(n)}
                        rules.append((p,q))
                H=HornSystem(n,rules)
                _,f=factor_minimal_generators(H,max_block_size=8)
                if not f: continue
                costs={v:rng.randrange(1,5) for v in range(n)}
                fail={v:Fraction(rng.randrange(0,4),10) for v in range(n)}
                budget=rng.randrange(1, sum(costs.values())+1)
                exact=brute_budget(H,budget,costs,fail)
                got=optimize_reliability_under_budget(H,budget,costs,fail,max_block_size=8)
                self.assertEqual(got['reliability'],exact[0],(n,rules,budget,costs,fail,got,exact))
                self.assertEqual(got['cost'],exact[1],(n,rules,budget,costs,fail,got,exact))
                checked+=1
        self.assertGreaterEqual(checked,100)

    def test_robust_factorization_against_global_bruteforce(self):
        rng=random.Random(331)
        for n in range(2,7):
            for _ in range(25):
                rules=[]
                for q in range(n):
                    for __ in range(rng.randrange(1,3)):
                        p={v for v in range(n) if rng.random()<0.4}
                        if not p: p={rng.randrange(n)}
                        rules.append((p,q))
                H=HornSystem(n,rules)
                dec,factors=factor_minimal_generators(H,max_block_size=8)
                blockers=[S for _,obs,_ in factors for S in obs]
                for r in range(2):
                    local=robust_factorized_seeds(H,r,max_block_size=8)[1]
                    product={frozenset().union(*choice) if choice else frozenset()
                             for choice in itertools.product(*[seeds for _,seeds in local])}
                    brute=[]
                    for k in range(n+1):
                        for c in itertools.combinations(range(n),k):
                            B=frozenset(c)
                            if all(len(B&S)>=r+1 for S in blockers) and not any(T<=B for T in brute):
                                brute.append(B)
                    self.assertEqual(product,set(brute))

if __name__=='__main__': unittest.main(verbosity=2)
