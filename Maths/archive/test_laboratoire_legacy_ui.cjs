// node test_laboratoire.cjs — aucune dépendance. Le DOM simulé teste les actions, pas le rendu.
const assert=require('node:assert/strict');
const html=require('node:fs').readFileSync(__dirname+'/../laboratoire_inference_v6.html','utf8');
const src=html.split('<script>')[1].split('</script>')[0];
const entries=new Map();
function element(){return {dataset:{},style:{setProperty(){}},classList:{add(){},remove(){},toggle(){}},
  setAttribute(){},removeAttribute(){},appendChild(){},append(){},addEventListener(k,f){this[k]=f;}};}
const document={createElement:element,querySelectorAll:()=>[],addEventListener(){},getElementById(id){
  if(!entries.has(id))entries.set(id,element());return entries.get(id);
}};
let seed=20261215;
const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
const math=Object.create(Math);math.random=random;
const timers=new Map();let handle=0;
function schedule(f,ms){assert.ok(Number.isFinite(ms));timers.set(++handle,f);return handle;}
function tick(){const [id,f]=timers.entries().next().value;timers.delete(id);f();}
const api=new Function('document','Math','setInterval','setTimeout','clearTimeout',src.replace('})();',
  'return {PolynomialInferenceCore,queenLines,queenColorUpperBound,buildMinesProblem,buildWumpusProblem,buildSudokuProblem,buildQueenProblem,setGame,createGame,doOneStep,ui,get game(){return game}};})();').replace('(() => {','return (() => {'))(document,math,()=>0,schedule,id=>timers.delete(id));
assert.doesNotMatch(html,/countModels|orbitLayout|queenOrbitLayout|\.certificate|heuristicMode|<option value="exact"|oracle_poly|compteur_hors_ligne/);
require('./compteur_hors_ligne.cjs')(api.PolynomialInferenceCore);
if(require.main!==module){module.exports=api;return;}
const {PolynomialInferenceCore:Core,ui}=api;
const seq=n=>Array.from({length:n},(_,i)=>i);
let plus=0,poly=0,unsat=0;
for(let t=0;t<1200;t++){
  const n=3+t%8,all=seq(n),initial=all.map(()=>random()<.1?+(random()<.5):-1);
  const rows=seq(1+t%7).map(()=>{
    const vars=all.filter(()=>random()<.5),lo=Math.floor(random()*(vars.length+1));
    return {vars,lo,hi:random()<.65?lo:vars.length};
  });
  const core=new Core(n,rows),counts=all.map(()=>0n);
  let total=0n;
  for(let m=0;m<2**n;m++){
    const bit=v=>(m>>v)&1;
    if(all.some(v=>initial[v]!==-1&&initial[v]!==bit(v)))continue;
    if(rows.some(c=>{const s=c.vars.reduce((z,v)=>z+bit(v),0);return s<c.lo||s>c.hi;}))continue;
    total++;for(const v of all)if(bit(v))counts[v]++;
  }
  const raw=core.countModels(initial);
  assert.equal(raw.total,total);assert.deepEqual(raw.ones,counts);
  const b=core.solve(initial),p=core.deepen(b);
  if(!total){unsat++;continue;}
  assert.ok(!b.contradiction);
  assert.ok(!p.contradiction);
  for(const i of all){
    const value=counts[i]===0n?0:counts[i]===total?1:-1;
    if(b.state[i]===-1&&value!==-1)plus++;
    for(const z of [p,b])if(z.state[i]!==-1)assert.equal(z.state[i],value);
  }
  const it=core.attempt(p.state,1,30);
  let step;
  do{
    step=it.next();
    const {state,solved}=step.value;
    for(const i of all)if(p.state[i]>=0)assert.equal(state[i],p.state[i]);
    for(const c of rows){
      const size=c.vars.reduce((s,i)=>s+state[i],0);
      assert.ok(size<=c.hi&&(!solved||size>=c.lo));
    }
  }while(!step.done);
  poly+=p.extra;
}
console.log({instances:1200,unsat,poly,plus});
// Les projections sont exercées sur des demandes disjointes, avec et
// sans exclusivité. Un oracle distinct contrôle toutes les conclusions.
let compiled=0,satisfiable=0;
for(let t=0;t<400;t++){
  const rows=seq(4).map(i=>({vars:[i*2,i*2+1],lo:1,hi:random()<.65?1:2}));
  for(let i=0;i<8;i++)for(let j=i+1;j<8;j++)
    if(random()<.22)rows.push({vars:[i,j],lo:0,hi:1});
  const c=new Core(8,rows),initial=Array(8).fill(-1);
  const a=c.deepen(c.solve(initial)),d=c.countModels(initial);
  if(a.graph?.products)compiled++;
  assert.ok(d.complete);
  if(d.total){
    satisfiable++;
    assert.ok(!a.contradiction);
    a.state.forEach((v,i)=>{if(v!==-1)assert.equal(BigInt(v)*d.total,d.ones[i]);});
  }
}
assert.ok(compiled>0&&satisfiable>0);
console.log({produits:400,compiled,satisfiable});
const total=p=>p.core.countModels(p.initial,200000).total;
assert.equal(total(api.buildSudokuProblem(Array(16).fill(0),4,2,2)),288n);
assert.equal(total(api.buildQueenProblem(Array(4).fill(-1),2,4)),24n);
assert.equal(total(api.buildQueenProblem(Array(4).fill(-1),2,2)),0n);
const w=api.buildWumpusProblem({rows:2,cols:2,pitTotal:1,wumpusAlive:true,
  cells:[{seen:true,percept:{breeze:true,stench:true}},{},{},{}]});
assert.equal(total(w),2n);
assert.deepEqual(w.core.countModels(w.initial).ones,[0n,1n,1n,0n,0n,1n,1n,0n]);
const big=new Core(100,[{vars:seq(100),lo:50,hi:50}]),unknown=Array(100).fill(-1);
assert.equal(big.countModels(unknown).total,100891344545564193334812497256n);
const cut=big.countModels(unknown,1);
assert.equal(cut.complete,false);assert.equal(cut.ones,undefined);
assert.ok(unknown.every(v=>v===-1));
// Au plus un des cinq premiers bits, exactement deux bits au total.
const clique=[{vars:seq(6),lo:2,hi:2}];
for(let i=0;i<5;i++)for(let j=0;j<i;j++)clique.push({vars:[i,j],lo:0,hi:1});
const example=new Core(6,clique),base=example.solve(Array(6).fill(-1));
assert.equal(example.deepen(base).state[5],1);
const result=example.countModels(base.state);
assert.deepEqual(result.ones,[1n,1n,1n,1n,1n,5n]);
assert.equal(result.total,5n);
assert.equal(big.countModels(unknown).nodes,2);
assert.equal(big.countModels(unknown).ones[0],50445672272782096667406248628n);
for(let n=1;n<=40;n++){
 const m=api.queenColorUpperBound(n);
 assert.ok(m>=n&&m<=n+3);
 if(n===2)assert.equal(m,4);else assert.ok(m%2&&m%3);
}
assert.equal(api.queenColorUpperBound(10),11);
// Le plafond des supports laisse cette portée ouverte. Si x0 vaut 1,
// au plus 50 des 100 variables restent disponibles pour 51 places.
const wide=new Core(101,[
  ...seq(50).map(i=>({vars:[0,i+1],lo:0,hi:1})),
  {vars:seq(100).map(i=>i+1),lo:51,hi:100}
]);
const start=wide.solve(Array(101).fill(-1));
assert.equal(wide.propagate(start).state[0],-1);
assert.equal(wide.deepen(start).state[0],0);
const field=id=>document.getElementById(id);
ui.speed.value=40;
for(const id of ['16s','5','7','6','8','9','10']){
  field('fixture').value=id;
  field('loadFixture').click();
  assert.equal(api.game.moves,0);
  if(id==='16s')assert.match(field('report').textContent,/24 placements/);
  if(['6','8','9','10'].includes(id))assert.match(field('stats').textContent,/Impossible/);
  if(id==='10'){
    assert.match(field('report').textContent,/χ = 11/);
    assert.match(field('stats').textContent,/35 \/ 35/);
    ui.queenSafeColors.click();
    assert.equal(api.game.colorCount,11);
    assert.ok(!api.doOneStep().stop);
    assert.equal(api.game.moves,0);assert.ok(api.game.preview);
    field('discard').click();assert.ok(!api.game.preview);
    assert.doesNotMatch(field('report').textContent,/impossible/i);
  }
}
ui.sudokuSize.value=4;ui.sudokuDifficulty.value='hard';ui.queenSize.value=4;ui.queenColorCount.value=5;
for(const name of ['mines','wumpus','sudoku','queen']){
  api.setGame(name);ui.rows.value=6;ui.cols.value=6;ui.hazard.value=6;
  let wins=0;
  for(let t=0;t<12;t++){
    api.createGame();const g=api.game;
    if(name==='mines')api.doOneStep();
    const before=g.moves;field('inspect').click();assert.equal(g.moves,before);
    for(let i=0;i<100&&g.status==='playing';i++){
      const res=api.doOneStep();
      assert.notEqual(g.status,'lost');
      if(res.stop)break;
    }
    wins+=+(g.status==='won');
  }
  console.log(name,wins,'victoires sur 12');
}
for(const n of [5,7,10,11,12,13]){
  field('fixture').value=String(n);
  field('loadFixture').click();
  ui.finish.click();assert.equal(timers.size,1);ui.stop.click();
  assert.equal(timers.size,0);assert.equal(api.game.moves,0);
  ui.finish.click();
  if(n>=11){
    tick();
    const walk=api.game.walk;
    assert.ok(walk&&api.game.preview);
    ui.stop.click();assert.equal(timers.size,0);
    ui.finish.click();tick();assert.equal(api.game.walk,walk);
  }
  let i=0;
  while(timers.size&&i++<200)tick();
  assert.ok(!ui.finish.disabled&&ui.stop.disabled);
  if(n===10){assert.equal(api.game.moves,0);assert.match(field('runState').textContent,/contradiction/);continue;}
  const g=api.game,colors=g.status==='won'?g.colors:g.preview;
  assert.equal(colors.length,n*n);
  const filled=colors.filter(x=>x>=0).length;
  assert.ok(filled>0);
  assert.equal(g.status==='won',filled===n*n);
  if(g.status!=='won')assert.ok(g.colors.every(x=>x<0));
  for(const line of api.queenLines(n)){
    const vals=line.map(i=>colors[i]).filter(x=>x>=0);
    assert.equal(new Set(vals).size,vals.length);
  }
  console.log('Bouton continu',n,filled,g.status);
  if(g.status!=='won'){
    ui.finish.click();tick();assert.equal(g.walk.seed,2);
    field('discard').click();assert.equal(timers.size,0);
    assert.ok(!g.walk&&!g.preview);
  }
}
for(const n of [11,12,13]){
  const clues=Array(n*n).fill(-1);
  clues[3]=2;clues[n+1]=6;clues[3*n+8]=4;
  const {core,initial}=api.buildQueenProblem(clues,n,n);
  const a=core.deepen(core.solve(initial));
  assert.ok(!a.contradiction);
  const walk=core.attempt(a.state,1,1000);
  let frame;
  do{
    frame=walk.next();
    const st=frame.value.state;
    initial.forEach((v,i)=>{if(v>=0)assert.equal(st[i],v);});
    for(const c of core.equations(true))assert.ok(c.vars.reduce((s,i)=>s+st[i],0)<=c.hi);
  }while(!frame.done);
  assert.ok(frame.value.removed>0);
}
field('fixture').value='16s';field('loadFixture').click();
const sudoku=api.game,original=sudoku.values.slice();
ui.finish.click();
let ticks=0;
while(timers.size&&ticks++<400)tick();
assert.equal(timers.size,0);
assert.ok(sudoku.status==='won'||sudoku.preview);
original.forEach((v,i)=>{if(v)assert.equal(sudoku.values[i],v);});
console.log('Sudoku 16 continu',sudoku.status,sudoku.moves);

