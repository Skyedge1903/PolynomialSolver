import json, sys, time
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from horn_nuclei import HornSystem, factor_minimal_generators, factor_statistics
from horn_reliability import optimize_reliability_under_budget, robust_factorized_seeds

m=100
rules=[]
for i in range(m):
    a,b=2*i,2*i+1
    rules.extend([({a},b),({b},a)])
H=HornSystem(2*m,rules)
start=time.perf_counter()
dec,factors=factor_minimal_generators(H,max_block_size=12)
factor_time=time.perf_counter()-start
stats=factor_statistics(factors)
q={v:Fraction(1,10) for v in range(2*m)}
costs={v:1 for v in range(2*m)}
budget=m+50
start=time.perf_counter()
opt=optimize_reliability_under_budget(H,budget,costs,q,max_block_size=12)
dp_time=time.perf_counter()-start
robust_dec, robust_factors=robust_factorized_seeds(H,1,max_block_size=12)
robust_count=1
robust_size=0
for _, local in robust_factors:
    robust_count*=len(local)
    if local:
        robust_size+=len(next(iter(local)))
expected=Fraction(99,100)**50 * Fraction(9,10)**50
results={
    'blocks':m,
    'variables':2*m,
    'rules':2*m,
    'terminal_block_sizes':[len(b.vertices) for b in dec.blocks],
    'minimal_generators_exact':stats['total_minimal_generators'],
    'minimal_generators_expected':str(2**m),
    'minimum_seed_cost':str(stats['minimum_cost']),
    'r1_robust_seed_count':robust_count,
    'r1_robust_seed_size':robust_size,
    'budget':budget,
    'failure_probability_each_variable':'1/10',
    'optimal_budget_seed_cost':opt['cost'],
    'optimal_budget_seed_size':len(opt['seed']),
    'optimal_budget_reliability':str(opt['reliability']),
    'optimal_budget_reliability_float':float(opt['reliability']),
    'closed_form_reliability':str(expected),
    'closed_form_matches':opt['reliability']==expected,
    'factorization_seconds':factor_time,
    'reliability_dp_seconds':dp_time,
}
out=ROOT/'results'/'reliability_frontier_results.json'
out.write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
