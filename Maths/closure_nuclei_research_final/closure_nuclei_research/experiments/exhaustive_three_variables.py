"""Exhaustive audit of all normalized definite-Horn rule families on 3 vars."""
import itertools, json, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from horn_nuclei import HornSystem, factor_minimal_generators

n=3
subsets=[frozenset(c) for k in range(n+1) for c in itertools.combinations(range(n),k)]
antichains=[]
for mask in range(1 << len(subsets)):
    family=[subsets[i] for i in range(len(subsets)) if (mask >> i) & 1]
    if all(not (a < b or b < a) for a,b in itertools.combinations(family,2)):
        antichains.append(family)

start=time.perf_counter(); checked=0
for choices in itertools.product(antichains, repeat=n):
    rules=[(premise, head) for head, family in enumerate(choices) for premise in family]
    H=HornSystem(n,rules)
    exact=set(H.all_minimal_stopping_sets(max_vertices=n))
    _, factors=factor_minimal_generators(H,max_block_size=n)
    factored={S for _, obs, _ in factors for S in obs}
    if exact != factored:
        raise AssertionError((rules, exact, factors))
    # Check the factorized minimal-generator family as well.
    prod_family={frozenset().union(*choice) if choice else frozenset()
                 for choice in itertools.product(*[f[2] for f in factors])}
    brute=[]
    for k in range(n+1):
        for c in itertools.combinations(range(n),k):
            B=frozenset(c)
            if H.closure(B)==frozenset(range(n)) and not any(T <= B for T in brute):
                brute.append(B)
    if prod_family != set(brute):
        raise AssertionError((rules, prod_family, brute))
    checked += 1

result={
    "variables":3,
    "minimal_premise_families_per_head":len(antichains),
    "normalized_rule_systems_exhaustively_checked":checked,
    "checks":"minimal stopping sets and product factorization of all minimal generators",
    "passed":True,
    "seconds":time.perf_counter()-start,
}
(ROOT/'results'/'exhaustive_three_variables.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
