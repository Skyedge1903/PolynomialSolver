function range(n){return Array.from({length:n},(_,i)=>i);}
class PolynomialInferenceCore {
  constructor(variableCount, constraints=[], allDifferent=[], options={}) {
    this.variableCount=variableCount;
    this.constraints=constraints.map(c=>({
      vars:[...new Set(c.vars)], lo:c.lo, hi:c.hi, label:c.label||'contrainte', derived:false
    }));
    this.allDifferent=allDifferent;
    this.maxDerived=options.maxDerived??96;
    this.maxAddsPerRound=options.maxAddsPerRound??24;
    this.maxPairChecks=options.maxPairChecks??180000;
  }
  solve(initialState) {
    const state=initialState.slice(), reasons=Array(this.variableCount).fill(null);
    let rounds=0, updates=0, contradiction=null, derivedCount=0, pairChecks=0, capped=false, converged=false;
    const pool=this.constraints.map(c=>({...c,vars:c.vars.slice()}));
    const byKey=new Map(pool.map(c=>[this.key(c.vars),c]));
    // Chaque variable est fixée au plus une fois ; chaque borne entière ne peut
    // être resserrée qu'un nombre polynomial de fois. Cette garde est donc
    // polynomialement bornée, sans confondre une stabilisation à la dernière
    // passe avec un dépassement de limite.
    const maxRounds=this.variableCount + 2*(this.constraints.length+this.maxDerived)*Math.max(1,this.variableCount) + 8;
    const assign=(v,value,why)=>{
      if(state[v]===value)return false;
      if(state[v]!==-1){contradiction=contradiction||`Affectations incompatibles sur la variable ${v}.`;return false;}
      state[v]=value;reasons[v]=why;updates++;return true;
    };
    while(rounds<maxRounds&&!contradiction){
      rounds++;let changed=false,derivedAdded=0;
      const residuals=[];
      // Propagation des bornes : somme inconnue ∈ [lo - déjà-vrais, hi - déjà-vrais].
      for(const c of pool){
        let ones=0;const vars=[];
        for(const v of c.vars){if(state[v]===1)ones++;else if(state[v]===-1)vars.push(v);}
        const lo=Math.max(0,c.lo-ones),hi=Math.min(vars.length,c.hi-ones);
        if(lo>hi){contradiction=`Contradiction dans « ${c.label} » : intervalle [${lo}, ${hi}] impossible.`;break;}
        if(!vars.length)continue;
        if(hi===0){for(const v of vars)changed=assign(v,0,`Borne supérieure de ${c.label}`)||changed;continue;}
        if(lo===vars.length){for(const v of vars)changed=assign(v,1,`Borne inférieure de ${c.label}`)||changed;continue;}
        residuals.push({vars,lo,hi,label:c.label,set:new Set(vars)});
      }
      if(contradiction)break;
      // Déduplication et intersection des intervalles sur un même ensemble.
      const grouped=new Map();
      for(const r of residuals){
        const key=this.key(r.vars),old=grouped.get(key);
        if(!old)grouped.set(key,{...r});
        else{old.lo=Math.max(old.lo,r.lo);old.hi=Math.min(old.hi,r.hi);if(old.lo>old.hi){contradiction=`Contraintes incompatibles sur le même ensemble (${old.label}, ${r.label}).`;break;}}
      }
      if(contradiction)break;
      const rs=[...grouped.values()];
      // Propagation par inclusion, avec réinjection des différences intermédiaires.
        // Index inversé variable -> contraintes qui la contiennent. Si A⊂B,
        // toute variable choisie dans A appartient forcément à B : les paires
        // disjointes sont donc éliminées sans même être comparées.
        const postings=new Map();
        for(const r of rs)for(const v of r.vars){let list=postings.get(v);if(!list){list=[];postings.set(v,list);}list.push(r);}
        outer: for(const small of rs){
          if(!small.vars.length)continue;
          let pivot=small.vars[0],candidateList=postings.get(pivot)||[];
          for(let k=1;k<small.vars.length;k++){const list=postings.get(small.vars[k])||[];if(list.length<candidateList.length){pivot=small.vars[k];candidateList=list;}}
          for(const large of candidateList){
            if(large.vars.length<=small.vars.length)continue;
            if(++pairChecks>this.maxPairChecks){capped=true;break outer;}
            let included=true;for(const v of small.vars){if(!large.set.has(v)){included=false;break;}}
            if(!included)continue;
            const diff=large.vars.filter(v=>!small.set.has(v));
            // Si sum(A)∈[a.lo,a.hi], sum(B)∈[b.lo,b.hi], alors
            // sum(B\A)∈[b.lo-a.hi,b.hi-a.lo]. C'est une borne nécessaire, donc sûre.
            const lo=Math.max(0,large.lo-small.hi),hi=Math.min(diff.length,large.hi-small.lo);
            if(lo>hi){contradiction=`Différence incompatible entre « ${small.label} » et « ${large.label} ».`;break outer;}
            if(lo===0&&hi===diff.length)continue;
            const key=this.key(diff),existing=byKey.get(key);
            if(existing){
              const nextLo=Math.max(existing.lo,lo),nextHi=Math.min(existing.hi,hi);
              if(nextLo>nextHi){contradiction=`Contraintes dérivées contradictoires pour ${key}.`;break outer;}
              if(nextLo!==existing.lo||nextHi!==existing.hi){existing.lo=nextLo;existing.hi=nextHi;changed=true;}
            }else if(derivedCount<this.maxDerived&&derivedAdded<this.maxAddsPerRound){
              const c={vars:diff.slice(),lo,hi,label:`Différence (${large.label} − ${small.label})`,derived:true};
              pool.push(c);byKey.set(key,c);derivedCount++;derivedAdded++;changed=true;
            }
          }
        }
      if(contradiction)break;
      // all-different : Régin / filtrage par graphe alternant. Un seul
      // appariement maximum saturant les cases suffit, puis les composantes
      // fortement connexes et les chemins vers les valeurs libres identifient
      // toutes les arêtes supportées. On évite un nouvel appariement par candidat.
      for(const group of this.allDifferent){
        const result=this.propagateAllDifferent(group,state,assign);
        if(result.contradiction){contradiction=result.contradiction;break;}
        changed=changed||result.changed;
      }
      if(!changed){converged=true;break;}
    }
    if(!converged&&rounds>=maxRounds&&!contradiction)contradiction='Limite interne de propagation atteinte ; aucun résultat n’est certifié au-delà.';
    return {state,reasons,rounds,updates,contradiction,stable:!contradiction,derivedCount,pairChecks,capped,constraintCount:pool.length};
  }
  key(vars){return [...vars].sort((a,b)=>a-b).join(',');}
  propagateAllDifferent(group,state,assign){
    const fixedByCell=new Map(),used=new Set();let changed=false;
    for(const cell of group.cells){
      const fixed=[];for(const value of group.values)if(state[group.varOf(cell,value)]===1)fixed.push(value);
      if(fixed.length>1)return {contradiction:`Plusieurs valeurs fixées dans « ${group.label} ».`};
      if(fixed.length){if(used.has(fixed[0]))return {contradiction:`Valeur répétée dans « ${group.label} ».`};used.add(fixed[0]);fixedByCell.set(cell,fixed[0]);}
    }
    const available=group.values.filter(value=>!used.has(value));
    const openCells=group.cells.filter(cell=>!fixedByCell.has(cell));
    if(openCells.length>available.length)return {contradiction:`Trop de cases pour les valeurs restantes dans « ${group.label} ».`};
    const domains=[];
    let uniform=true;
    for(let i=0;i<openCells.length;i++){
      const cell=openCells[i];
      for(const value of used){const v=group.varOf(cell,value);if(state[v]===-1)changed=assign(v,0,`Valeur déjà utilisée dans ${group.label}`)||changed;}
      const domain=available.filter(value=>state[group.varOf(cell,value)]!==0);
      if(!domain.length)return {contradiction:`Aucun candidat dans « ${group.label} ».`};
      if(domain.length!==available.length)uniform=false;
      domains.push(domain);
    }
    // Graphe biparti complet : il existe une injection pour toute case et
    // chaque arête appartient à au moins un appariement saturant les cases.
    if(uniform)return {changed};
    if(!openCells.length)return {changed};

    const U=openCells.length,V=available.length,valueIndex=new Map(available.map((v,i)=>[v,i]));
    const matchCell=Array(U).fill(-1),matchValue=Array(V).fill(-1);
    const order=range(U).sort((a,b)=>domains[a].length-domains[b].length);
    // Chemins augmentants BFS : appariement maximum en temps polynomial.
    for(const root of order){
      const queue=[root],seenCells=new Uint8Array(U),seenValues=new Uint8Array(V),parentValue=Array(V).fill(-1);
      seenCells[root]=1;let free=-1;
      for(let qi=0;qi<queue.length&&free<0;qi++){
        const cell=queue[qi];
        for(const value of domains[cell]){
          const vi=valueIndex.get(value);if(seenValues[vi])continue;
          seenValues[vi]=1;parentValue[vi]=cell;const owner=matchValue[vi];
          if(owner<0){free=vi;break;}
          if(!seenCells[owner]){seenCells[owner]=1;queue.push(owner);}
        }
      }
      if(free<0)return {contradiction:`Aucun appariement complet dans « ${group.label} ».`};
      let vi=free;
      while(true){const cell=parentValue[vi],previous=matchCell[cell];matchCell[cell]=vi;matchValue[vi]=cell;if(previous<0)break;matchValue[previous]=-1;vi=previous;}
    }

    // Graphe alternant orienté : arêtes appariées valeur -> case,
    // arêtes non appariées case -> valeur.
    const count=U+V,adj=Array.from({length:count},()=>[]),rev=Array.from({length:count},()=>[]);
    const edge=(from,to)=>{adj[from].push(to);rev[to].push(from);};
    for(let i=0;i<U;i++)for(const value of domains[i]){
      const vi=valueIndex.get(value),vn=U+vi;
      if(matchCell[i]===vi)edge(vn,i);else edge(i,vn);
    }
    // Kosaraju itératif (évite toute profondeur récursive dépendant de la grille).
    const seen=new Uint8Array(count),finish=[];
    for(let root=0;root<count;root++)if(!seen[root]){
      const stack=[[root,0]];seen[root]=1;
      while(stack.length){const top=stack[stack.length-1],node=top[0];if(top[1]<adj[node].length){const next=adj[node][top[1]++];if(!seen[next]){seen[next]=1;stack.push([next,0]);}}else{finish.push(node);stack.pop();}}
    }
    const component=Array(count).fill(-1);let componentId=0;
    for(let k=finish.length-1;k>=0;k--){const root=finish[k];if(component[root]>=0)continue;const stack=[root];component[root]=componentId;while(stack.length){const node=stack.pop();for(const prev of rev[node])if(component[prev]<0){component[prev]=componentId;stack.push(prev);}}componentId++;}
    // Toute valeur libre peut terminer un chemin alternant. Les valeurs
    // atteignables en sens inverse (dans le graphe orienté) supportent aussi
    // l'arête qui y mène ; les autres arêtes ne sont supportées que par un cycle.
    const canReachFree=new Uint8Array(count),queue=[];
    for(let vi=0;vi<V;vi++)if(matchValue[vi]<0){const node=U+vi;canReachFree[node]=1;queue.push(node);}
    for(let qi=0;qi<queue.length;qi++){const node=queue[qi];for(const prev of rev[node])if(!canReachFree[prev]){canReachFree[prev]=1;queue.push(prev);}}
    for(let i=0;i<U;i++)for(const value of domains[i]){
      const vi=valueIndex.get(value);if(matchCell[i]===vi)continue;
      const node=U+vi;
      if(component[i]!==component[node]&&!canReachFree[node]){
        const variable=group.varOf(openCells[i],value);
        if(state[variable]===-1)changed=assign(variable,0,`Arête sans appariement support dans ${group.label}`)||changed;
      }
    }
    return {changed};
  }

}
module.exports=PolynomialInferenceCore
