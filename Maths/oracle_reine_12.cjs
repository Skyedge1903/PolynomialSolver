// Banc indépendant du moteur interactif. Les parcours exhaustifs de ce fichier
// sont réservés à l'analyse de la famille à deux réflexions sur Q12.
const assert=require('node:assert/strict');
const n=12,seq=n=>Array.from({length:n},(_,i)=>i);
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

const raw=classes.flat(),bits=seq(n*n).map(i=>1n<<BigInt(i)),masks=seq(2*n-1).flatMap(d=>[0,1].map(s=>bits.reduce((m,b,i)=>m|((s?Math.floor(i/n)-i%n+n-1:Math.floor(i/n)+i%n)===d?b:0n),0n)));
const center=masks.slice(n*2-2,n*2);
const P=raw.filter(m=>center.every(c=>c&m));

const full=(1n<<144n)-1n;
function rotate(m,t){
 let r=0n;for(let i=0;i<144;i++)if(m&bits[i]){
 let a=i/12|0,b=i%12;
 if(t&4)b=11-b;for(let s=0;s<(t&3);s++) [a,b]=[b,11-a];r|=bits[a*12+b];}return r;
}
let F=new Map();
for(let m of P){
 let H=[...new Set([0,2,4,6].map(t=>rotate(m,t)))],u=0n;
 if(H.length===4&&H.every(x=>{if(x&u)return false;u|=x;return true;}))F.set(u,H);
}
let Q=[...F.keys()];let answers=[];
for(let i=0;i<Q.length;i++)for(let j=0;j<i;j++)if(!(Q[i]&Q[j])){
 let third=full^Q[i]^Q[j];
 if(F.has(third)&&Q.indexOf(third)<j)answers.push([Q[i],Q[j],third]);
}
console.log('quadrants',Q.length,answers.length);
const feasible=(m,a,b)=>seq(6).every(i=>[0,1].every(d=>seq(6).filter(j=>(d?a:b)>>j&1&&m&bits[d?j*12+i:i*12+j]).length===1));
const halves=seq(64).filter(m=>m&1&&seq(6).filter(i=>m>>i&1).length===3);
let splits=[];
for(const u of halves)for(const v of halves){
 const solutions=answers.filter(a=>a.every(m=>feasible(m,u,v)));
 if(solutions.length)splits.push([u,v,solutions.length]);
}
const picked=answers.filter(a=>a.every(m=>feasible(m,19,7)));
console.log({classes:raw.length,diagonales:P.length,orbites:Q.length,
  partitions:answers.length,decoupages:splits,retenu:picked.length});
assert.deepEqual([raw.length,P.length,Q.length,answers.length,picked.length],[14200,9440,1153,132,1]);
// Vérification directe des 10 296 paires, sans réutiliser queenLines.
// Vérification indépendante du témoin historique du rapport.
const report=require('node:fs').readFileSync(__dirname+'/rapport_reine_12.html','utf8');
const grid=[...report.matchAll(/<button data-k="(\d+)"[^>]*>(\d+)<\/button>/g)];
const colors=grid.map(m=>Number(m[1]));
assert.equal(colors.length,144);
const witness=seq(12).map(k=>colors.reduce((m,x,i)=>x===k?m|bits[i]:m,0n));
for(let i=0;i<144;i++)for(let j=0;j<i;j++){
 const dr=Math.abs((i/12|0)-(j/12|0)),dc=Math.abs(i%12-j%12);
 if(!dr||!dc||dr===dc)assert.notEqual(colors[i],colors[j]);
}
assert.equal(new Set(colors).size,12);
for(let k=0;k<12;k+=4){
 const combined=witness.slice(k,k+4).reduce((a,b)=>a|b);
 assert.ok(picked[0].includes(combined));
 for(let d=0;d<4;d++)assert.equal(rotate(witness[k],[0,6,4,2][d]),witness[k+d]);
}
const columns=[0,4,8].map(k=>seq(12).map(r=>colors.slice(r*12,r*12+12).indexOf(k)));
console.log(JSON.stringify({columns}));
assert.deepEqual(grid.map(m=>Number(m[2])-1),colors);
new Function(report.split('<script>')[1].split('</script>')[0]);
console.log('Rapport vérifié sur les 144 cases.');
