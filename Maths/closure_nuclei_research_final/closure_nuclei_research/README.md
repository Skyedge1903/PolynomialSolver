# Horn nuclei: exact factorization, robustness and reliability

Dependency-free Python 3.10+ research prototype for finite definite-Horn reconstruction systems.

## What is implemented

- Exact Horn closure and stopping-set tests.
- Polynomially verifiable minimal-stopping-set certificates via internal hyper-reachability.
- Coarse recursive decomposition by empty-closure kernel and dependency-graph SCCs.
- Exhaustive enumeration of minimal stopping sets inside bounded terminal nuclei.
- Canonical refinement by connected components of the obstruction co-occurrence graph.
- Exact product factorization of all inclusion-minimal generators.
- Exact counts, weighted optimum, optimal-solution counts, marginals and cost polynomial.
- `r`-failure robust seeds (multiple transversals).
- Independent-failure reliability using exact rational probabilities.
- Exact budgeted reliability optimizer using dynamic programming over disjoint factors.

## Files

- `src/horn_nuclei.py`: Horn rules, closure, stopping sets, coarse SCC nuclei, fine obstruction-support factorization, generator statistics, and minimality certificates.
- `src/horn_reliability.py`: robust seeds, local reliability, exact budgeted reliability DP.
- `src/horn_seed_search.py`: coatom obstruction oracle, exact branch-and-bound, robust seed search, and lazy primal-dual approximation.
- `src/horn_nucleus_factorization.py`: exact recursive terminal-nucleus factorization of all minimal generators, weighted optimum, counts, marginals, and cost polynomial without enumerating minimal stopping sets.
- `tests/`: unit and differential tests against brute force.
- `experiments/`: exhaustive factorization and oracle checks, set-cover reductions, primal-dual certificates, SCC refinement, and large reliability/robustness benchmarks.
- `results/`: captured experiment outputs.
- `NOTE_RECHERCHE_FR.md`: original mathematical research log.
- `NOTE_OBSTRUCTION_ORACLE_AND_FPT.md`: coatom oracle, exact search, FPT, robust losses, primal-dual approximation, and Set Cover hardness reduction.

## Quick start

```bash
cd closure_nuclei_research
python -m unittest discover -s tests -v
python experiments/experiment_scc_refinement.py
```

Run the larger validation / benchmark:

```bash
python experiments/exhaustive_three_variables.py
python experiments/experiment_large_reliability.py
python experiments/experiment_obstruction_oracle.py
python experiments/experiment_set_cover_and_primal_dual.py
python experiments/experiment_terminal_nucleus_factorization.py
python experiments/experiment_budgeted_reliability_by_nuclei.py
python experiments/experiment_budgeted_reliability_extended.py
```

## Model assumptions

The logical system uses deterministic definite-Horn rules `premise -> head`. A selected variable may independently fail with a specified probability. Costs in the budgeted optimizer are positive integers; probabilities are exact rationals when supplied as `Fraction` or decimal strings/numbers converted through their decimal representation.

## New result: exact factorization by terminal nuclei

The recursive fact-removal/SCC decomposition partitions all minimal stopping sets into disjoint terminal nuclei. Consequently the entire family of inclusion-minimal generators is a Cartesian product of local families. The new factorizer enumerates only the subsets inside each terminal nucleus; it does not enumerate stopping sets or the global product. If `kappa` is the maximum terminal nucleus size, this yields an exact FPT algorithm with a conservative bound `O(kappa * 2**kappa * poly(n,m,L))`. The complete local families support exact weighted optimization, counts, marginals, and cost polynomials.

Validation: 200 random systems (1–8 variables) matched the full global minimal-generator family and weighted optimum by brute force; a 2,000-variable system with 1,000 two-variable nuclei represented exactly `2**1000` minimal generators after examining 4,000 local subsets.

## Complexity and limits

The SCC decomposition is polynomial. The fine obstruction-interaction graph is constructed after enumerating minimal stopping sets in each coarse terminal nucleus. Let kappa0 be the largest coarse terminal nucleus and lambda the largest fine obstruction-support component. Minimal stopping-set enumeration is not polynomial in general; `max_block_size` limits the coarse-nucleus enumeration (parameter kappa0). After refinement, reliability optimization is exact, exponential in lambda and pseudo-polynomial in the integer budget. Correlated failures across different factors are not covered by the product reliability theorem.

## Latest exact budgeted-reliability experiment

`NOTE_FIABILITE_BUDGETEE.md` gives the theorem, recurrence, complexity and assumptions. The optimizer enumerates, inside each terminal nucleus, every selected subset and every surviving subset, computes its exact local reliability using rational arithmetic, and combines the factors by a knapsack dynamic program. It is exact under independent failures and integer inspection costs.

The extended differential script checks 200 random systems (1–8 variables) against global brute force. Its large benchmark uses 1,000 two-variable nuclei (2,000 variables and 2,000 rules), budget 1,500, and failure probability 0.1 per selected variable. It returns 500 singly selected pairs and 500 doubly selected pairs, with exact reliability `(9/10)**500 * (99/100)**500` (about `8.686643900269858e-26`). The recorded run used 3,750,000 DP transitions and took about 16.47 s; timings are machine-dependent.

## Scientific status

The note distinguishes elementary consequences and known ingredients from the candidate contribution. SCC-based decomposition of candidate keys is already present in Saiedian–Spencer (1996); stopping-set/coatom enumeration has significant hardness results (Zhu, 2026). The new prototype's emphasis is the fine obstruction-support factorization and its use for exact fault-tolerant and budgeted probabilistic reconstruction. Academic priority is not claimed.
