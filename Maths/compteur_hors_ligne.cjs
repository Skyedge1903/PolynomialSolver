// Instrumentation des tests uniquement. Aucun import depuis la page.
const range=n=>Array.from({length:n},(_,i)=>i);
module.exports=Core=>{
  class Counter extends Core{
  // Diagramme de décision en couches. Deux préfixes ayant les mêmes sommes
  // sur toutes les contraintes encore ouvertes ont exactement les mêmes suffixes.
  countModels(state,budget=60000){
    let nodes=1,width=1,work=0,merged=0;
    const stop=reason=>({complete:false,reason,nodes,width,merged});
    const empty=()=>({complete:true,total:0n,ones:state.map(()=>0n),nodes,width,merged});
    if(state.length>20000||state.filter(x=>x===-1).length>3000)return stop('taille du modèle');
    const rows=[],seen=new Set(),degree=state.map(()=>0);
    for(const c of this.equations(true)){
      let fixed=0;const vars=[];
      for(const v of c.vars){if(state[v]===1)fixed++;else if(state[v]===-1)vars.push(v);}
      const lo=Math.max(0,c.lo-fixed),hi=Math.min(vars.length,c.hi-fixed);
      if(lo>hi)return empty();
      if(!lo&&hi===vars.length)continue;
      const key=this.key(vars)+'/'+lo+'/'+hi;
      if(seen.has(key))continue;
      seen.add(key);rows.push({vars,lo,hi});
      if(vars.length<=12)for(const v of vars)degree[v]++;
    }
    // Les cases hors frontière passent en dernier. Les deux dangers d'une
    // même case du Wumpus sont adjacents dans l'ordre de décision.
    const order=(this.order||range(state.length)).filter(v=>state[v]===-1);
    if(!this.order&&!this.allDifferent.length)order.sort((x,y)=>Number(!!degree[y])-Number(!!degree[x]));
    // Une classe de m variables d'incidence identique n'a que m+1 choix
    // de somme. Le poids C(m,x) conserve la multiplicité des configurations.
    const incidence=state.map(()=>[]);
    rows.forEach((r,j)=>{for(const v of r.vars)incidence[v].push(j);});
    const classes=new Map();
    for(const v of order){
      const key=incidence[v].join(',');
      if(!classes.has(key))classes.set(key,[]);
      classes.get(key).push(v);
    }
    const groups=[...classes.values()],at=[];
    groups.forEach((group,i)=>{for(const v of group)at[v]=i;});
    const starts=groups.map(()=>[]);
    for(const r of rows){
      r.positions=new Set(r.vars.map(v=>at[v]));
      r.left=r.vars.length;
      starts[Math.min(...r.positions)].push(r);
    }
    const root={prefix:1n},layers=[];
    let active=[],layer=[root];root.sums=[];
    for(let i=0;i<groups.length;i++){
      active.push(...starts[i]);
      const m=groups[i].length;
      work+=(m+1)*layer.length*(active.length+1);
      if(work>budget*60)return stop('budget de transitions');
      const touched=active.map(r=>r.positions.has(i));
      active.forEach((r,j)=>{if(touched[j])r.left-=m;});
      const next=new Map(),choose=[1n];
      for(let x=1;x<=m;x++)choose[x]=choose[x-1]*BigInt(m-x+1)/BigInt(x);
      for(const node of layer){
        if(m>1)node.edges=[];
        branch:for(let x=0;x<=m;x++){
          const sums=[];
          for(let j=0;j<active.length;j++){
            const r=active[j],sum=(node.sums[j]||0)+(touched[j]?x:0);
            if(sum>r.hi||sum+r.left<r.lo)continue branch;
            // Une borne supérieure désormais inatteignable permet de
            // fusionner les sommes qui satisfont déjà la borne inférieure.
            if(r.left)sums.push(sum>=r.lo&&sum+r.left<=r.hi?r.lo:sum);
          }
          const key=sums.join(',');
          let child=next.get(key);
          if(!child){
            if(nodes>=budget)return stop('budget de nœuds');
            nodes++;
            child={sums,prefix:0n};next.set(key,child);
          }else merged++;
          child.prefix+=node.prefix*choose[x];
          if(m>1)node.edges.push({child,weight:choose[x],marked:choose[x]*BigInt(x)/BigInt(m)});
          else if(x)node.one=child;else node.zero=child;
        }
        node.sums=null;
      }
      if(!next.size)return empty();
      layers.push(layer);layer=[...next.values()];width=Math.max(width,layer.length);
      active=active.filter(r=>r.left);
    }
    // Un passage inverse suffit pour toutes les marginales, sans arrondi.
    for(const node of layer)node.suffix=1n;
    const ones=state.map(()=>0n);
    for(let i=groups.length-1;i>=0;i--){
      let count=0n;
      for(const node of layers[i]){
        if(node.edges){
          node.suffix=0n;
          for(const e of node.edges){
            node.suffix+=e.weight*e.child.suffix;
            // Une variable donnée est vraie dans C(m-1,x-1) choix.
            count+=node.prefix*e.marked*e.child.suffix;
          }
        }else{
          node.suffix=(node.zero?.suffix??0n)+(node.one?.suffix??0n);
          if(node.one)count+=node.prefix*node.one.suffix;
        }
      }
      for(const v of groups[i])ones[v]=count;
    }
    const total=root.suffix;
    state.forEach((x,v)=>{if(x===1)ones[v]=total;});
    return {complete:true,total,ones,nodes,width,merged,groups:groups.length,free:order.length};
  }

  }
  Core.prototype.countModels=Counter.prototype.countModels;
};
