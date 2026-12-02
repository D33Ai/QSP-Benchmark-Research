const fs = require('node:fs');
const path = require('node:path');
const { performance } = require('node:perf_hooks');
const ids = ['i014','i020','i022','i031','i040','i042','new054'];
const cap = 12, budgetMs = 250;

function experimentDir(args = process.argv.slice(2)) {
  const flag = args.indexOf('--experiment');
  let dir = flag < 0 ? __dirname : path.resolve(args[flag+1] || '.');
  for(;;){
    if(fs.existsSync(path.join(dir,'data/inputs/archive_i014.json')) && fs.existsSync(path.join(dir,'evidence/archive_i014.json'))) return dir;
    const parent=path.dirname(dir);
    if(flag>=0 || parent===dir) throw Error('Pass --experiment <dataset directory containing data/inputs and evidence>.');
    dir=parent;
  }
}

function solve(raw) {
  const began = performance.now();
  let weights = [];
  let peakWidth = 0, blockedWidth = null, steps = 0, recognized = false;
  function result(decision, reason, extra = {}) {
    return { decision, reason, recognized, variables: weights.length, peakWidth, blockedWidth, steps, ms: +(performance.now()-began).toFixed(3), ...extra };
  }
  function budget() { if(performance.now()-began>=budgetMs) throw new Error('time'); }
  try {
    let payload;
    try { payload=typeof raw==='string'?JSON.parse(raw):null; } catch { return result('DEFER','invalid JSON'); }
    if(!payload || !Array.isArray(payload.weights_hex) || !payload.weights_hex.every(v=>typeof v==='string' && /^0x[0-9a-f]+$/i.test(v))) return result('DEFER','expected weights_hex hexadecimal strings');
    weights=payload.weights_hex.map(BigInt);
    const rows = new Map();
    for(let v=0; v<weights.length; v++) {
      let w = weights[v];
      if(w<0n) return result('DEFER','negative input');
      let i=0;
      while(w) {
        let d = Number(w&7n);
        if(d>1) return result('DEFER','nonbinary octal digit');
        if(d) { if(!rows.has(i)) rows.set(i,[]); rows.get(i).push(v); }
        w >>= 3n; i++;
      }
      budget();
    }
    const scopes = [...rows.values()];
    if(scopes.some(s=>s.length>7)) return result('DEFER','possible carry');
    recognized = true;
    if(scopes.some(s=>s.length%2)) { budget(); return result('NO','odd row', { oddRow:[...rows].find(([k,s])=>s.length%2)[0] }); }
    const factors = scopes.map(vars=>{
      const table = new Uint8Array(2**vars.length);
      for(let m=0;m<table.length;m++){let pop=0; for(let s=m;s;s&=s-1) pop++; table[m]=+(2*pop===vars.length);}
      return {vars,table};
    });
    const graph = Array.from(weights,()=>new Set());
    for(const vars of scopes) for(const i of vars) for(const j of vars) if(i!==j) graph[i].add(j);
    const active = new Set(weights.keys()), reverse=[];
    while(active.size){
      budget();
      let take, bestFill=Infinity, bestDegree=Infinity, minDegree=Infinity;
      for(const v of active){
        const ns=[...graph[v]], d=ns.length;
        minDegree=Math.min(minDegree,d);
        if(d>cap) continue;
        let fill=0;
        for(let i=0;i<d;i++) for(let j=i+1;j<d;j++) if(!graph[ns[i]].has(ns[j])) fill++;
        if(fill<bestFill || (fill===bestFill&&d<bestDegree)){take=v; bestFill=fill; bestDegree=d;}
      }
      if(take===undefined){blockedWidth=minDegree; return result('DEFER','remaining minimum degree exceeds width cap');}
      const ns=[...graph[take]].sort((a,b)=>a-b);
      peakWidth=Math.max(peakWidth,ns.length);
      const deps=[];
      for(let i=factors.length-1;i>=0;i--) if(factors[i].vars.includes(take)) deps.push(factors.splice(i,1)[0]);
      const masks=deps.map(f=>f.vars.map(v=>v===take?0:1<<(1+ns.indexOf(v))));
      const pick=new Int8Array(2**ns.length); pick.fill(-1);
      let any=false;
      for(let m=0;m<pick.length;m++){
        if((m&255)===0) budget();
        for(let bit=0;bit<2;bit++){
          let ok=true;
          for(let i=0;i<deps.length;i++){
            const mm=masks[i];
            let index=0;
            for(let j=0;j<mm.length;j++){const value=mm[j] ? +((((m<<1)&mm[j])!==0)) : bit; index|=(value<<j);}
            if(!deps[i].table[index]){ok=false; break;}
          }
          if(ok){pick[m]=bit; any=true;break;}
        }
      }
      if(!any) { budget(); return result('NO','empty existential factor',{eliminated:take,eliminationOrder:[...reverse.map(step=>step.take),take]}); }
      reverse.push({take,ns,pick});
      if(ns.length) factors.push({vars:ns,table:Uint8Array.from(pick,x=>+(x>=0))});
      for(const v of ns){graph[v].delete(take); for(const u of ns) if(u!==v) graph[v].add(u);}
      active.delete(take); steps++;
    }
    const chosen=new Uint8Array(weights.length);
    for(const {take,ns,pick} of reverse.reverse()){
      let idx=0;
      for(let j=0;j<ns.length;j++) idx|=(chosen[ns[j]]<<j);
      if(pick[idx]<0) throw new Error('reconstruction failed');
      chosen[take]=pick[idx];
    }
    let left=0n,right=0n;
    const witness=[];
    for(let v=0;v<weights.length;v++){if(chosen[v]){left+=weights[v];witness.push(v);}else right+=weights[v];}
    if(left!==right) throw new Error('raw integer witness mismatch');
    budget();
    return result('YES','raw equal-sum witness',{witness});
  }catch(e){if(e.message==='time') return result('DEFER','time budget'); throw e;}
}
if(require.main===module){
  const dir = path.join(experimentDir(),'data/inputs');
  const results=ids.map(id=>({id,...solve(fs.readFileSync(path.join(dir,'archive_'+id+'.json'),'utf8'))}));
  fs.writeFileSync(path.join(__dirname,'replay-decisions.json'),JSON.stringify({cap,budgetMs,results},null,2));
  for(const {witness,eliminationOrder,...rest} of results) console.log(JSON.stringify({...rest,witnessSize:witness?.length}));
}
module.exports={solve,ids,experimentDir};

