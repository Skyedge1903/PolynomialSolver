# Reproduction

Requires Python 3.10+; no third-party packages.

From the project directory:

```bash
python -m unittest discover -s tests -v
python experiments/exhaustive_three_variables.py
python experiments/experiment_scc_refinement.py
python experiments/experiment_large_reliability.py
python experiments/experiment_obstruction_oracle.py
python experiments/experiment_set_cover_and_primal_dual.py
python experiments/experiment_terminal_nucleus_factorization.py
python experiments/experiment_budgeted_reliability_by_nuclei.py
python experiments/experiment_budgeted_reliability_extended.py
```

Expected checks:

- 29 unit tests pass (latest run: 2.524 s).
- 8,000 normalized 3-variable Horn systems and 64,000 seed/oracle queries pass exhaustive checks.
- 100 Set Cover reductions match direct set-cover enumeration.
- 100 primal-dual certificates and their `sigma` approximation bounds verify against brute-force optima.
- A 1,000-variable directed cycle is solved for one arbitrary failure with a robust seed of size 2.
- 8,000 normalized 3-variable rule systems pass exhaustive comparison of minimal stopping sets and minimal generators.
- The 4-variable SCC example yields one coarse SCC and two fine obstruction factors `{0,1}` and `{2,3}`.
- The 1,000-factor benchmark returns exactly `2**1000` minimal generators, a unique 1-failure-robust seed of size 2,000, and an exact budgeted reliability matching `(99/100)**500 * (9/10)**500`.

Timing values in the JSON are machine-dependent and should not be treated as performance guarantees.

- 200 random systems (1–8 variables): the full Cartesian product of local minimal-generator families matches global brute force, and weighted optima match exactly.
- 1,000 independent two-variable nuclei: 2,000 variables, 4,000 local subsets examined, exactly `2**1000` global minimal generators represented implicitly.


## Budgeted independent-failure reliability

The extended check is run with:

```bash
python experiments/experiment_budgeted_reliability_extended.py
```

It checks 200 random Horn systems against a global brute-force optimizer and runs the 1,000-pair benchmark. The result is exact rational arithmetic; wall time depends on the machine.
