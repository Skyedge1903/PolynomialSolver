"""Random differential tests of hyper-reachability minimality certificates."""
import itertools, json, random, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from horn_nuclei import HornSystem, minimal_stopping_certificate, verify_minimal_stopping_certificate

rng = random.Random(20261207)
start = time.perf_counter()
systems = 0
subsets_checked = 0
minimal_sets = 0
for n in range(4, 9):
    for _ in range(250):
        rules = []
        for q in range(n):
            for __ in range(rng.randrange(0, 4)):
                premise = {v for v in range(n) if rng.random() < 0.32}
                rules.append((premise, q))
        H = HornSystem(n, rules)
        for mask in range(1, 1 << n):
            S = frozenset(i for i in range(n) if (mask >> i) & 1)
            brute = H.stopping(S) and not any(
                H.stopping(T)
                for k in range(1, len(S))
                for T in (frozenset(c) for c in itertools.combinations(S, k))
            )
            cert = minimal_stopping_certificate(H, S)
            if (cert is not None) != brute:
                raise AssertionError((n, rules, S, brute, cert))
            if cert is not None:
                if not verify_minimal_stopping_certificate(H, S, cert):
                    raise AssertionError(("bad certificate", n, rules, S, cert))
                minimal_sets += 1
            subsets_checked += 1
        systems += 1

result = {
    "seed": 20261207,
    "variables": "4..8",
    "systems": systems,
    "nonempty_subsets_checked": subsets_checked,
    "minimal_stopping_sets_certified": minimal_sets,
    "comparison": "certificate criterion vs exhaustive proper-subset test",
    "passed": True,
    "seconds": time.perf_counter() - start,
}
(ROOT / "results" / "minimality_hyperreachability_random.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
