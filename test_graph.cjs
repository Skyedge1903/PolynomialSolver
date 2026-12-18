// Run with node test_graph.cjs from the repository root.
const fs = require("node:fs");
const assert = require("node:assert/strict");
const html = fs.readFileSync("laboratoire_inference_v6.html","utf8");
const script = html.split("<script>")[1].split("</script>")[0];
const kernel = script.slice(script.indexOf("class PolynomialInferenceCore"),script.indexOf("function neighbors"));
const adapter = fs.readFileSync("graph-coloring.js","utf8");
const {Core, graphProblem, graphStructure, makeGraph, parseDimacs} = new Function(
  "range", kernel + adapter +
  ";return {Core:PolynomialInferenceCore,graphProblem,graphStructure,makeGraph,parseDimacs}"
)(n=>Array.from({length:n},(_,i)=>i));

function strict(g, structure, k) {
  const result = graphProblem(Core,g,structure,k);
  while (result.left.size && !result.fixed && !result.blocked) result.step(false);
  assert.equal(result.choices,0);
  return result;
}

const diamond = parseDimacs("p edge 4 5\ne 1 2\ne 1 3\ne 2 3\ne 2 4\ne 3 4");
const d = strict(diamond,graphStructure(diamond),3);
assert.equal(d.equalities,1);
assert.equal(d.forced,1);
assert.equal(d.colors[0],d.colors[3]);
assert.throws(()=>parseDimacs("p edge 3 2\ne 1 2\ne 2 1"));

// Independent exhaustive oracle for strict mode, including disconnected graphs.
function verify(g, structure, k) {
  const result = strict(g,structure,k);
  const colors = [];
  let valid = 0;
  function visit(v) {
    if (v===g.n) {
      valid++;
      assert(!result.blocked);
      assert(result.colors.every((c,i)=>c<0 || c===colors[i]));
      return;
    }
    for (let c=0;c<k;c++) {
      if (structure.seeds.some(s=>s.includes(v) && s.indexOf(v)!==c)) continue;
      if ([...g.adj[v]].some(u=>u<v && colors[u]===c)) continue;
      colors[v]=c;
      visit(v+1);
    }
  }
  visit(0);
  if (!result.blocked && !result.left.size) assert(valid>0);
}

let count = 0;
for (let n=1;n<=5;n++) {
  for (let mask=0;mask<2**(n*(n-1)/2);mask++) {
    const edges = [];
    let bit = 1;
    for (let i=0;i<n;i++) for (let j=0;j<i;j++,bit*=2) if (mask&bit) edges.push([i,j]);
    const g = makeGraph(n,edges), structure = graphStructure(g);
    for (let k=1;k<=Math.min(4,n);k++) {
      verify(g,structure,k);
      count++;
    }
  }
}
console.log(count,"strict cases verified");
