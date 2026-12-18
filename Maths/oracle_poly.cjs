// node oracle_poly.cjs — l'oracle intervient uniquement après la déduction.
// Pour n couleurs, chaque classe occupe exactement une case par ligne et
// colonne. La première ligne choisit un représentant par permutation.
const assert=require('node:assert/strict');
const {buildQueenProblem:queen,buildSudokuProblem:sudoku,PolynomialInferenceCore:Core}=require('./test_laboratoire.cjs');
const seq=n=>Array.from({length:n},(_,i)=>i);
function polynomial(core,b){
 const previous=core.countModels;
 core.countModels=()=>{throw Error('appel du compteur dans le mode polynomial');};
 try{return core.deepen(b);}finally{core.countModels=previous;}
}
function check(a,d){
 assert.ok(d.complete);
 if(!d.total)return;
 assert.ok(!a.contradiction,a.contradiction);
 a.state.forEach((v,i)=>{if(v!==-1)assert.equal(d.ones[i],BigInt(v)*d.total,'variable '+i);});
}
// Oracle indépendant de coloration, restreint à n couleurs. Les masques
// d'une couleur sont compilés par ligne. Le second étage additionne les
// préfixes de même occupation puis calcule les marginales en sens inverse.
function covers(n){
 const classes=seq(n).map(()=>[]);
 function visit(r,mask,col,up,down,first){
   if(r===n){classes[first].push(mask);return;}
   for(let c=0;c<n;c++){
     const a=1<<c,b=1<<(r+c),d=1<<(r-c+n);
     if(col&a||up&b||down&d)continue;
     visit(r+1,mask|1n<<BigInt(r*n+c),col|a,up|b,down|d,r?first:c);
   }
 }
 visit(0,0n,0,0,0,0);
 const levels=[new Map([[0n,1n]])];
 for(const list of classes){
   const next=new Map();
   for(const [p,w] of levels.at(-1))for(const m of list)if(!(p&m))next.set(p|m,(next.get(p|m)||0n)+w);
   levels.push(next);
 }
 const full=(1n<<BigInt(n*n))-1n,total=levels.at(-1).get(full)||0n;
 let suffix=new Map([[full,1n]]);
 const ones=Array(n*n*n).fill(0n);
 for(let c=n-1;c>=0;c--){
   const next=new Map();
   for(const [p,w] of levels[c])for(const m of classes[c]){
     if((p&m)||!suffix.has(p|m))continue;
     const count=suffix.get(p|m);
     next.set(p,(next.get(p)||0n)+count);
     for(let i=0;i<n*n;i++)if(m&(1n<<BigInt(i)))ones[i*n+c]+=w*count;
   }
   suffix=next;
 }
 return {ones,total,complete:true};
}
for(let n=4;n<=10;n++){
 const blank=Array(n*n).fill(-1),q=queen(blank,n,n),a=polynomial(q.core,q.core.solve(q.initial));
 const p=queen(blank.map((_,i)=>i<n?i:-1),n,n),b=p.core.solve(p.initial),r=polynomial(p.core,b);
 const s=new Core(n*n,p.lines.map((vars,i)=>({vars,lo:+(i<2*n),hi:1})));
 const single=polynomial(s,s.solve(blank)),ds=s.countModels(blank,800000);
 check(single,ds);
 const d=covers(n);check(r,d);

 if(d.total){assert.ok(!a.contradiction);assert.equal(a.extra,0);}
 if(n<=6){
   const direct=p.core.countModels(b.state,200000);
   assert.equal(direct.total,d.total);assert.deepEqual(direct.ones,d.ones);
 }
 const forced=d.total?d.ones.filter((k,i)=>b.state[i]===-1&&(k===0n||k===d.total)).length:0;
 console.log('Reine',n,'couleur isolée',String(ds.total),single.extra,'normalisé',String(d.total),'nouveau',r.contradiction?'réfuté':r.extra,'oracle',d.total?forced:'impossible','vide',a.contradiction?'réfuté':'ouvert');
 assert.equal(!!a.contradiction,!d.total);
 if(n===10){
   assert.equal(d.total,0n);
   assert.ok(r.contradiction);
   assert.equal(a.graph.pivots,35);
   assert.equal(a.graph.rejected,a.graph.pivots);
   assert.equal(a.graph.products,450);
   const disabled=queen(blank,n,n);
   disabled.core.products=()=>undefined;
   assert.ok(!polynomial(disabled.core,disabled.core.solve(disabled.initial)).contradiction);
   const partial=queen(blank.map((x,i)=>i===36?4:x),n,n);
   assert.ok(polynomial(partial.core,partial.core.solve(partial.initial)).contradiction);
 }
 if(d.total)assert.equal(r.extra,forced);
 if(n===6){assert.equal(single.extra,12);assert.ok(a.contradiction);}
 if(n===5)assert.equal(r.extra,20);
}
let seed=27;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
const sol=seq(256).map(i=>(i%16+4*Math.floor(i/16)+Math.floor(i/64))%16+1);
let summary={positions:0,checked:0,forced:0,recovered:0,extra:0,placements:0};
for(const ratio of [.56,.5,.46,.42,.39,.35,.32,.49,.5,.51,.52,.53,.54,.55,.49,.5,.51,.52,.53,.54,.55]){
 const p=sudoku(sol.map(x=>rnd()<ratio?x:0),16,4,4);
 const b=p.core.solve(p.initial),r=polynomial(p.core,b);
 const d=p.core.countModels(b.state,25000);
 assert.ok(!r.contradiction);
 r.state.forEach((v,i)=>{if(v!==-1)assert.equal(v,+(sol[Math.floor(i/16)]===1+i%16));});
 if(d.complete){assert.ok(d.total>0n);check(r,d);}
 const forced=d.complete?d.ones.filter((k,i)=>b.state[i]===-1&&(k===0n||k===d.total)).length:'?';

 summary.positions++;summary.extra+=r.extra;
 summary.placements+=r.state.filter((x,i)=>x===1&&b.state[i]===-1).length;
 if(d.complete){summary.checked++;summary.forced+=forced;summary.recovered+=r.extra;}
 console.log('S',ratio,d.complete?String(d.total):'-',r.extra,'/',forced,r.state.filter((x,i)=>x===1&&b.state[i]===-1).length,r.graph?.pairs);
}
assert.equal(summary.forced,summary.recovered);
console.log('Sudoku 16 × 16',summary);
// Positions partielles avec solutions témoins. Le témoin reste hors du noyau.
for(const n of [5,7,11]){
 let extra=0;
 for(let t=0;t<10;t++){
   const solution=seq(n*n).map(i=>(i%n+2*Math.floor(i/n)+t)%n);
   const p=queen(solution.map(c=>rnd()<.06+.025*t?c:-1),n,n);
   const b=p.core.solve(p.initial),r=polynomial(p.core,b);
   assert.ok(!r.contradiction,r.contradiction);extra+=r.extra;
   r.state.forEach((v,i)=>{if(v!==-1)assert.equal(v,+(solution[Math.floor(i/n)]===i%n));});
   if(n===5){const d=p.core.countModels(b.state,120000);if(d.complete)check(r,d);}
 }
 console.log('Reine',n,'10 positions partielles, faits supplémentaires',extra);
}
