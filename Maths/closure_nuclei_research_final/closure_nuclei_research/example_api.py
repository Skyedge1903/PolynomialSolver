from fractions import Fraction
from src.horn_nuclei import HornSystem, factor_minimal_generators, factor_statistics, robust_local_transversals
from src.horn_reliability import optimize_reliability_under_budget, robust_factorized_seeds

# One coarse strongly-connected dependency block, two disjoint minimal obstructions.
H = HornSystem(4, [({0, 2}, 1), ({1}, 0), ({0, 2}, 3), ({3}, 2)])
coarse, factors = factor_minimal_generators(H)
print("coarse SCC blocks:", [sorted(b.vertices) for b in coarse.blocks])
print("fine obstruction factors:", [sorted(block) for block, _, _ in factors])
print("generator statistics:", factor_statistics(factors))

# One-failure robust inspection set.
_, robust = robust_factorized_seeds(H, failures_tolerated=1)
print("one-failure robust local choices:", [(sorted(block), [sorted(s) for s in seeds]) for block, seeds in robust])

# Budgeted independent failures: exact rational probability.
q = {0: Fraction(1, 10), 1: Fraction(1, 5), 2: Fraction(1, 4), 3: Fraction(1, 10)}
opt = optimize_reliability_under_budget(H, budget=3, costs={v: 1 for v in range(4)}, failure_probabilities=q)
print("optimal seed:", sorted(opt["seed"]))
print("cost:", opt["cost"], "reliability:", opt["reliability"])
