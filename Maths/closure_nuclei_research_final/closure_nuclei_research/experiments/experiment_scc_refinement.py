import json, sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from horn_nuclei import HornSystem, factor_minimal_generators, factor_statistics
from horn_reliability import robust_factorized_seeds, optimize_reliability_under_budget

# Irredundant cross-premises make the raw dependency graph one SCC,
# although its minimal obstructions are disjoint pairs.
H=HornSystem(4,[({0,2},1),({1},0),({0,2},3),({3},2)])
dec,factors=factor_minimal_generators(H)
stats=factor_statistics(factors)
q={0:Fraction(1,10),1:Fraction(1,5),2:Fraction(1,4),3:Fraction(1,10)}
robust=robust_factorized_seeds(H,1)[1]
opt=optimize_reliability_under_budget(H,3,{v:1 for v in range(4)},q)
result={
 "raw_terminal_sccs":[sorted(b.vertices) for b in dec.blocks],
 "canonical_obstruction_factors":[sorted(b) for b,_,_ in factors],
 "minimal_obstructions":[[sorted(s) for s in obs] for _,obs,_ in factors],
 "number_minimal_generators":stats['total_minimal_generators'],
 "robust_r1_local_seeds":[[sorted(s) for s in seeds] for _,seeds in robust],
 "budget":3,
 "unit_costs":True,
 "failure_probabilities":{str(k):str(v) for k,v in q.items()},
 "optimal_seed":sorted(opt['seed']),
 "optimal_cost":opt['cost'],
 "exact_reliability":str(opt['reliability']),
 "reliability_float":float(opt['reliability']),
}
(ROOT/'results'/'scc_refinement_example.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
