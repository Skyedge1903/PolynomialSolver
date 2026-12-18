const assert = require("node:assert/strict");
const Core = require("./inference.cjs");
const html = require("node:fs").readFileSync(
  __dirname + "/laboratoire_inference_v6.html",
  "utf8",
);
assert(
  html.replaceAll("\r", "").includes(Core.toString().replaceAll("\r", "")),
  "V6 and inference.cjs diverged",
);
const exact = (vars, count) => ({ vars, lo: count, hi: count });
const demo = new Core(3, [exact([0, 1], 1), exact([0, 1, 2], 1)]);
assert.deepEqual(demo.solve([-1, -1, -1]).state, [-1, -1, 0]);
assert(demo.solve([-1, -1, 1]).contradiction);
// Check soundness against all binary assignments for pairs of constraints.
const vars = (mask) => [0, 1, 2, 3].filter((i) => mask & (1 << i));
const models = Array.from({ length: 16 }, (_, n) =>
  [0, 1, 2, 3].map((i) => (n >> i) & 1),
);
for (let a = 1; a < 16; a++)
  for (let b = 1; b < 16; b++)
    for (let k = 0; k <= vars(a).length; k++) {
      const constraints = [exact(vars(a), k), exact(vars(b), 1)];
      const valid = models.filter((row) =>
        constraints.every(
          (c) => c.vars.reduce((v, i) => v + row[i], 0) === c.lo,
        ),
      );
      const result = new Core(4, constraints).solve([-1, -1, -1, -1]);
      if (valid.length) assert(!result.contradiction);
      for (const row of valid)
        result.state.forEach((v, i) => assert(v === -1 || v === row[i]));
    }
console.log("V6 inference checks passed");
