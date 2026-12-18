"""Exhaustive and scale experiments for the on-demand minimal-obstruction oracle."""
from __future__ import annotations
import itertools, json, random, sys, time
from fractions import Fraction
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from closure_nuclei_research.src.horn_nuclei import HornSystem
from closure_nuclei_research.src.horn_seed_search import (
    extract_minimal_stopping_set, verify_obstruction_oracle,
    minimum_weight_generator,
)


def brute_min(sysH, weights):
    best = None; best_cost = None
    n = sysH.n
    for mask in range(1 << n):
        B = {v for v in range(n) if (mask >> v) & 1}
        if sysH.closure(B) == frozenset(range(n)):
            c = sum((weights[v] for v in B), Fraction(0))
            if best_cost is None or c < best_cost:
                best, best_cost = frozenset(B), c
    return best, best_cost


def all_antichains(subsets):
    out=[]
    for mask in range(1 << len(subsets)):
        f=[subsets[i] for i in range(len(subsets)) if (mask >> i)&1]
        if all(not (a < b or b < a) for a,b in itertools.combinations(f,2)):
            out.append(f)
    return out

start=time.perf_counter()
n=3
subsets=[frozenset(c) for k in range(n+1) for c in itertools.combinations(range(n),k)]
anti=all_antichains(subsets)
checked=0; oracle_checks=0
for choices in itertools.product(anti, repeat=n):
    rules=[(p,q) for q,fam in enumerate(choices) for p in fam]
    H=HornSystem(n,rules)
    weights={0:Fraction(1,2),1:Fraction(2,3),2:Fraction(5,4)}
    exact, exact_cost=brute_min(H,weights)
    got=minimum_weight_generator(H,weights)
    if got.cost != exact_cost or H.closure(got.seed) != frozenset(range(n)):
        raise AssertionError((rules, exact, exact_cost, got))
    # The oracle must produce a globally inclusion-minimal stopping set disjoint
    # from every non-generating seed.
    for mask in range(1 << n):
        B={v for v in range(n) if (mask>>v)&1}
        if H.closure(B) == frozenset(range(n)):
            if extract_minimal_stopping_set(H,B) is not None:
                raise AssertionError((rules,B,"unexpected obstruction"))
        else:
            S=extract_minimal_stopping_set(H,B)
            if S is None or not verify_obstruction_oracle(H,B,S):
                raise AssertionError((rules,B,S,"invalid obstruction"))
        oracle_checks += 1
    checked += 1

# A non-enumerative scale family: disjoint 2-cycles.  There are 2^k minimum
# generators, but the oracle/solver need not list them.
scale=[]
for k in (10,25,50,100,200):
    rules=[]
    for i in range(k):
        a,b=2*i,2*i+1
        rules.extend([({a},b),({b},a)])
    H=HornSystem(2*k,rules)
    weights={v:Fraction((v%7)+1) for v in range(2*k)}
    t=time.perf_counter(); result=minimum_weight_generator(H,weights); elapsed=time.perf_counter()-t
    expected=sum(min(weights[2*i],weights[2*i+1]) for i in range(k))
    if result.cost != expected or H.closure(result.seed)!=frozenset(range(2*k)):
        raise AssertionError((k,result,expected))
    scale.append({"blocks":k,"variables":2*k,"minimal_generators":str(2**k),
                  "optimal_cost":str(result.cost),"search_nodes":result.nodes,
                  "obstructions_generated":result.obstruction_count,"seconds":elapsed})

result={
    "exhaustive_systems_n3":checked,
    "oracle_queries":oracle_checks,
    "scale_instances":scale,
    "all_passed":True,
    "seconds_total":time.perf_counter()-start,
}
(ROOT/'results'/'obstruction_oracle_experiments.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
