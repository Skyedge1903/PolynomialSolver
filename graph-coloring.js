"use strict";

function makeGraph(n, edges) {
  const adj = Array.from({length:n}, () => new Set());
  for (const [a,b] of edges) {
    if (!adj[a] || !adj[b] || a === b) throw Error("Sommet hors limites ou boucle.");
    if (adj[a].has(b)) throw Error("Arête en double.");
    adj[a].add(b);
    adj[b].add(a);
  }
  return {n, edges, adj};
}

function parseDimacs(text) {
  let n, m;
  const edges = [];
  for (const [i,raw] of text.split(/\r?\n/).entries()) {
    const line = raw.trim();
    if (!line || /^c(?:\s|$)/i.test(line)) continue;
    const header = /^p\s+(?:edge|col)\s+(\d+)\s+(\d+)$/i.exec(line);
    if (header && !n) {
      n = Number(header[1]);
      m = Number(header[2]);
      if (!n || n > 2000 || m > Math.min(100000,n*(n-1)/2))
        throw Error("Taille ou nombre d’arêtes hors limites.");
      continue;
    }
    const edge = /^e\s+(\d+)\s+(\d+)$/i.exec(line);
    if (!n || !edge || edges.length >= m) throw Error("DIMACS invalide à la ligne " + (i+1));
    edges.push([Number(edge[1])-1, Number(edge[2])-1]);
  }
  if (!n || edges.length !== m) throw Error("En-tête absent ou nombre d’arêtes incorrect.");
  return makeGraph(n, edges);
}

// Every edge remains a constraint. Extra cliques strengthen propagation,
// but a bounded search for cliques need not find a maximum clique.
function graphStructure({adj,n}) {
  const order = Array.from(adj.keys()).sort((a,b)=>adj[b].size-adj[a].size);
  const component = new Int32Array(n).fill(-1);
  const seeds = [], groups = [], keys = new Set();
  const membership = adj.map(()=>[]);
  for (const root of order) {
    if (component[root] < 0) {
      const queue = [root], id = seeds.length;
      seeds.push([]);
      component[root] = id;
      for (const v of queue) for (const u of adj[v]) {
        if (component[u] < 0) { component[u]=id; queue.push(u); }
      }
    }
    const id = component[root];
    if (seeds[id].length === adj[root].size+1 && seeds[id].includes(root)) continue;
    const clique = [root];
    const neighbors = [...adj[root]].sort((a,b)=>adj[b].size-adj[a].size);
    for (const u of neighbors) {
      if (clique.every(v=>adj[u].has(v))) clique.push(u);
      if (clique.length === 64 && n > 450) break;
    }
    if (clique.length > seeds[id].length) seeds[id] = clique;
    const key = clique.slice().sort((a,b)=>a-b).join(",");
    if (clique.length < 3 || keys.has(key)) continue;
    keys.add(key);
    groups.push(clique);
    for (const v of clique) membership[v].push(clique);
  }
  return {seeds,groups,membership,lower:Math.max(...seeds.map(s=>s.length))};
}

// In a k-clique each colour occurs exactly once. Subtract the common
// k-1 terms of two such constraints: their opposite vertices are equal.
// Merge these equalities transitively, independently of colour labels.
function cliqueEqualities(structure, n, k) {
  const parent = Int32Array.from({length:n}, (_,i)=>i);
  function root(v) {
    while (parent[v] !== v) v = parent[v] = parent[parent[v]];
    return v;
  }
  const faces = new Map();
  for (const group of structure.groups) {
    if (group.length !== k) continue;
    const sorted = [...group].sort((a,b)=>a-b);
    for (const v of sorted) {
      const key = sorted.filter(u=>u!==v).join(",");
      if (faces.has(key)) parent[root(v)] = root(faces.get(key));
      else faces.set(key,v);
    }
  }
  const classes = Array.from({length:n},()=>[]);
  for (let v=0;v<n;v++) classes[root(v)].push(v);
  return Array.from({length:n},(_,v)=>classes[root(v)]);
}

// Incremental adapter of PolynomialInferenceCore. Store the one-hot domains
// once, wake only changed constraints and reuse the core's matching filter.
function graphProblem(Core, graph, structure, k) {
  const {adj,n} = graph;
  const values = Array.from({length:k},(_,i)=>i);
  const varOf = (v,c)=>v*k+c;
  const core = new Core(k,[{vars:values,lo:1,hi:1,label:"Une couleur par sommet"}]);
  const state = new Int8Array(n*k).fill(-1);
  const remaining = new Int32Array(n).fill(k);
  const pending = new Set(), dirty = new Set(structure.groups);
  const peers = cliqueEqualities(structure,n,k);
  const seed = new Map();
  // Colour labels may be permuted independently in disconnected components.
  for (const clique of structure.seeds) clique.forEach((v,c)=>seed.set(v,c));
  const result = {
    left:new Set(adj.keys()), colors:Array(n).fill(-1), used:0,
    forced:0, choices:0, filtered:0, symmetric:0, k, step,
    equalities:n-new Set(peers).size
  };
  if (k < structure.lower) result.blocked = "Une clique exige au moins "+structure.lower+" couleurs.";
  if (result.equalities && graph.edges.some(([a,b])=>peers[a]===peers[b]))
    result.blocked = "Deux sommets adjacents sont forcés à la même couleur par les cliques.";

  function exclude(index) {
    if (state[index] === 0) return false;
    const color=index%k;
    for (const u of peers[Math.floor(index/k)]) remove(varOf(u,color));
    return true;
  }
  function remove(index) {
    if (state[index] === 0) return;
    const v = Math.floor(index/k);
    if (state[index] === 1) { result.blocked="Deux voisins ont la même couleur."; return false; }
    state[index]=0;
    remaining[v]--;
    if (!remaining[v]) result.blocked="Domaine vide au sommet "+(v+1)+".";
    if (remaining[v]===1) pending.add(v);
    for (const group of structure.membership[v]) dirty.add(group);
  }
  function filter() {
    // When every domain has at least |C| entries, every edge of the
    // bipartite domain graph belongs to a saturating matching.
    for (const group of dirty) {
      dirty.delete(group);
      const cells = group.filter(v=>result.left.has(v));
      if (cells.length<2 || cells.every(v=>remaining[v]>=cells.length)) continue;
      const check = core.propagateAllDifferent(
        {cells,values,varOf,label:"Clique de "+cells.length+" sommets"},state,
        (index,value)=>{
          if (value!==0) throw Error("Propagation inattendue");
          const changed=exclude(index);
          if (changed) result.filtered++;
          return changed;
        });
      if (check.contradiction) result.blocked=check.contradiction;
      if (result.blocked || pending.size) break;
    }
  }

  function step(allowChoice) {
    if (!result.left.size || result.blocked) return;
    if (!seed.size && !pending.size) filter();
    if (result.blocked) return;
    const v = seed.keys().next().value ?? pending.values().next().value ?? result.left.values().next().value;
    const start=v*k;
    const input=state.slice(start,start+k);
    if (seed.has(v)) {
      if (input[seed.get(v)]===0) { result.blocked="Symétrie incompatible avec les contraintes."; return; }
      input[seed.get(v)]=1;
    }
    let inference=core.solve(input);
    let color=inference.state.indexOf(1);
    result.kind=seed.has(v) ? "Symétrie" : "Déduction";
    if (inference.contradiction) { result.blocked=inference.contradiction; return; }
    if (color<0) {
      if (!allowChoice) { result.fixed=true; return; }
      // Canonical first available label only after reaching a fixed point.
      color=inference.state.indexOf(-1);
      input[color]=1;
      inference=core.solve(input);
      if (inference.contradiction) { result.blocked=inference.contradiction; return; }
      result.kind="Choix libre";
      result.choices++;
    } else if (seed.has(v)) result.symmetric++;
    else result.forced++;
    result.fixed=false;
    state.set(inference.state,start);
    result.colors[v]=color;
    result.used=Math.max(result.used,color+1);
    result.last=v;
    result.left.delete(v);
    seed.delete(v);
    pending.delete(v);
    for (const u of peers[v]) {
      if (u===v || !result.left.has(u)) continue;
      for (const c of values) if (c!==color) remove(varOf(u,c));
    }
    // For x[v,c]=1 every binary edge bound x[v,c]+x[u,c]≤1 forces x[u,c]=0.
    for (const u of adj[v]) exclude(varOf(u,color));
    if (!result.left.size && graph.edges.some(([a,b])=>result.colors[a]===result.colors[b]))
      result.blocked="Conflit de coloration.";
  }
  return result;
}

function initGraphLab(Core) {
  const el = id => document.getElementById(id);
  const canvas = el("graphCanvas"), ctx = canvas.getContext("2d");
  const budget = el("graphBudget"), choices = el("graphChoices"), run = el("runGraph"), single = el("graphStep");
  const hue = i => "hsl(" + ((263 + i*137.508)%360) + " 92% 72%)";
  let graph, structure, solver, positions, frame, edges, revision = 0, retries = 0;

  function message(text, error=false) {
    el("graphMessage").classList.toggle("error",error);
    el("graphMessage").textContent = text;
  }

  function layout() {
    const {n} = graph;
    const spiral = n > 12;
    positions = graph.adj.map((_,i) => {
      const a = i * (spiral ? 2.399963 : 2*Math.PI/n) - Math.PI/2;
      const r = n === 1 ? 0 : spiral ? Math.sqrt((i+.5)/n) : .87;
      return [600 + 530*r*Math.cos(a),380 + 330*r*Math.sin(a)];
    });
    edges = document.createElement("canvas");
    edges.width = canvas.width;
    edges.height = canvas.height;
    const pen = edges.getContext("2d");
    pen.strokeStyle = "rgba(181,153,255," + Math.min(.38,25/Math.max(1,graph.edges.length)) + ")";
    pen.lineWidth = n > 120 ? 1 : 2;
    for (const [a,b] of graph.edges) {
      pen.beginPath();
      pen.moveTo(...positions[a]);
      pen.lineTo(...positions[b]);
      pen.stroke();
    }
  }

  function draw() {
    const {n} = graph, {colors,left,used,last} = solver;
    ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(edges,0,0);
    const radius = Math.min(32,142/Math.sqrt(n));
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "bold " + Math.floor(radius*.86) + "px monospace";
    positions.forEach(([x,y],v) => {
      const color = colors[v];
      ctx.fillStyle = color < 0 ? "#302648" : hue(color);
      ctx.strokeStyle = v === last ? "#fff" : color < 0 ? "#957bc5" : "#1a122a";
      ctx.lineWidth = v === last ? 3 : 1.5;
      ctx.beginPath();
      ctx.arc(x,y,radius,0,Math.PI*2);
      ctx.fill();
      ctx.stroke();
      if (n<=100) {
        ctx.fillStyle = color<0 ? "#efeaff" : "#120923";
        ctx.fillText(v+1,x,y);
      }
    });
    el("graphProgress").textContent = (n-left.size)+" / "+n+" sommets · "+used+" couleur"+(used===1?"":"s");
    const palette = el("graphPalette");
    if (palette.childElementCount !== used) {
      palette.replaceChildren();
      for (let i=0;i<used;i++) {
        const dot = document.createElement("i");
        dot.style.background = hue(i);
        dot.title = "Couleur "+(i+1);
        palette.append(dot);
      }
    }
    const plural = (count,label)=>count+" "+label+(count===1?"":"s");
    el("graphSummary").textContent = [
      "Palette "+solver.k, solver.symmetric+" par symétrie", plural(solver.forced,"déduction"),
      solver.choices+" choix", plural(solver.filtered,"exclusion")+" par appariement",
      plural(solver.equalities,"égalité")+" entre cliques",
      retries && plural(retries,"relance")
    ].filter(Boolean).join(" · ");
    const stopped = !left.size || (solver.blocked && !canRetry());
    single.disabled = !!frame || !!stopped;
    run.disabled = !!stopped;
    run.textContent = frame ? "Ⅱ Pause" : left.size === n ? "▶ Colorer" : "▶ Reprendre";
    if (solver.blocked) return message(solver.blocked+(solver.choices ? " Blocage local, sans preuve d’impossibilité." : ""),true);
    if (solver.fixed) return message("Point fixe · aucune couleur imposée. Autorisez les choix libres pour poursuivre.");
    message(!left.size ? "Coloration vérifiée · aucun conflit" : last == null ?
      "Prêt à colorer" : solver.kind+" · sommet "+(last+1)+" → couleur "+(colors[last]+1));
  }

  function pause() {
    cancelAnimationFrame(frame);
    frame = null;
    if (solver) draw();
  }
  function reset() {
    pause();
    retries=0;
    const k = Math.min(graph.n,Math.max(1,Math.trunc(Number(budget.value)||structure.lower)));
    budget.value=k;
    solver = graphProblem(Core,graph,structure,k);
    draw();
  }
  function canRetry() {
    return el("growPalette").checked && solver.k<graph.n;
  }
  function tick() {
    const start = performance.now();
    try {
      let count = frame && (graph.n>128 || retries) ? graph.n : 1;
      do {
        solver.step(choices.checked);
        if (solver.blocked && canRetry()) {
          const k=Math.max(structure.lower,solver.k+1);
          retries++;
          budget.value=k;
          solver=graphProblem(Core,graph,structure,k);
          break;
        }
        if (solver.blocked || solver.fixed) { frame=null; break; }
      } while (--count && solver.left.size && performance.now()-start < 8);
      frame = solver.left.size && frame ? requestAnimationFrame(tick) : null;
      draw();
    } catch (error) {
      pause();
      message(error.message,true);
    }
  }
  function load(next,name) {
    pause();
    graph = next;
    structure = graphStructure(graph);
    budget.max = graph.n;
    budget.value = structure.lower;
    el("graphBound").textContent = "Plus grande clique trouvée · "+structure.lower+" sommets";
    const m = graph.edges.length, n = graph.n;
    el("graphName").textContent = name;
    el("graphStats").textContent = n+" sommets · "+m+" arêtes · "+(n>1?200*m/n/(n-1):0).toFixed(1)+" %";
    solver = null;
    layout();
    reset();
  }
  function generate() {
    revision++;
    const size = el("graphSize");
    if (!size.reportValidity() || !size.value) return;
    const n = size.valueAsNumber, p = Number(el("density").value)/100;
    const pairs = [];
    for (let a=0;a<n;a++) for (let b=a+1;b<n;b++) if (Math.random()<p) pairs.push([a,b]);
    load(makeGraph(n,pairs),"Graphe aléatoire");
  }
  async function importFile(file) {
    if (!file) return;
    const id = ++revision;
    pause();
    try {
      if (file.size>4000000) throw Error("Fichier trop volumineux (4 Mo maximum).");
      const text = await file.text();
      if (id===revision) load(parseDimacs(text),file.name);
    } catch (error) { if (id===revision) message(error.message,true); }
  }
  const drop = el("dropGraph");
  drop.ondragover = e => { e.preventDefault(); drop.classList.add("over"); };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = e => { e.preventDefault(); drop.classList.remove("over"); importFile(e.dataTransfer.files[0]); };
  el("graphFile").onchange = e => { importFile(e.target.files[0]); e.target.value=""; };
  el("density").oninput = e => el("densityOut").textContent = e.target.value+" %";
  el("generateGraph").onclick = generate;
  el("clearGraph").onclick = budget.onchange = reset;
  el("growPalette").onchange = () => { if (solver.blocked) reset(); };
  run.onclick = () => { if (frame) pause(); else frame=requestAnimationFrame(tick); };
  single.onclick = tick;
  el("exportGraph").onclick = () => {
    const lines = ["p edge "+graph.n+" "+graph.edges.length];
    graph.edges.forEach(([a,b])=>lines.push("e "+(a+1)+" "+(b+1)));
    solver.colors.forEach((c,i)=>{ if(c>=0) lines.push("c color "+(i+1)+" "+(c+1)); });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([lines.join("\n")+"\n"],{type:"text/plain"}));
    link.download = "spectral.col";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
  return {show(){ if (!graph) generate(); else draw(); }, pause, reset};
}

