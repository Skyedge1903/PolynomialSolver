"""Large factorized fault-tolerance / reliability benchmark."""
import json, sys, time
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from horn_nuclei import HornSystem, factor_minimal_generators, factor_statistics
from horn_reliability import optimize_reliability_under_budget, robust_factorized_seeds

m=1000
rules=[]
for i in range(m):
    a,b=2*i,2*i+1
    rules.extend([({a},b),({b},a)])
H=HornSystem(2*m,rules)
start=time.perf_counter(); dec,factors=factor_minimal_generators(H,max_block_size=12); factor_s=time.perf_counter()-start
stats=factor_statistics(factors)
start=time.perf_counter(); _,robust_factors=robust_factorized_seeds(H,1,max_block_size=12); robust_s=time.perf_counter()-start
robust_count=1; robust_size=0
for _, local in robust_factors:
    robust_count *= len(local)
    if local: robust_size += len(next(iter(local)))
q={v:Fraction(1,10) for v in range(2*m)}
costs={v:1 for v in range(2*m)}
budget=m+500
start=time.perf_counter(); opt=optimize_reliability_under_budget(H,budget,costs,q,max_block_size=12); dp_s=time.perf_counter()-start
closed=Fraction(99,100)**500 * Fraction(9,10)**500
result={
 "blocks":m,"variables":2*m,"rules":2*m,
 "terminal_block_sizes":sorted(set(len(b.vertices) for b in dec.blocks)),
 "minimal_generators":str(stats['total_minimal_generators']),
 "minimal_generators_bits":stats['total_minimal_generators'].bit_length(),
 "minimum_seed_cost":str(stats['minimum_cost']),
 "r1_robust_seed_count":robust_count,
 "r1_robust_seed_size":robust_size,
 "budget":budget,"failure_probability_per_variable":"1/10",
 "optimal_seed_cost":opt['cost'],"optimal_seed_size":len(opt['seed']),
 "exact_reliability":str(opt['reliability']),
 "closed_form_reliability":str(closed),
 "matches_closed_form":opt['reliability']==closed,
 "factorization_seconds":factor_s,"robust_seed_seconds":robust_s,
 "budget_dp_seconds":dp_s,
}
(ROOT/'results'/'large_reliability_1000_blocks.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
