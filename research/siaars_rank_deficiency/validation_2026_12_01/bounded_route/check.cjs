const fs = require('node:fs');
const path = require('node:path');
const {solve,ids,experimentDir}=require('./probe.cjs');
const experiment=experimentDir();
const dir=path.join(experiment,'data/inputs');
const data = ids.map(id=>fs.readFileSync(path.join(dir,'archive_'+id+'.json'),'utf8'));
const frozen = JSON.parse(fs.readFileSync(path.join(__dirname,'decisions.json'),'utf8')).results;
function ensure(ok,reason){ if(!ok) throw Error(reason); }
function encode(weights){return JSON.stringify({weights_hex:weights.map(w=>'0x'+w.toString(16))});}
function fromRows(n, rows){
  const w=Array(n).fill(0n);
  rows.forEach((r,i)=>r.forEach(v=>{w[v]+=1n<<(3n*BigInt(i));}));
  return w;
}
let state=20809931;
function random(n){state=(Math.imul(1664525,state)+1013904223)>>>0;return state%n;}
let yes=0,no=0;
for(let test=0;test<150;test++){
  const n=4+random(7), rows=[];
  for(let i=0;i<2+test%7;i++){
    const perm=Array.from({length:n},(_,i)=>i);
    for(let i=n-1;i>0;i--){let j=random(i+1);[perm[i],perm[j]]=[perm[j],perm[i]];}
    const size=(test%7===0 && i===0)?3:(2+2*random(2));
    rows.push(perm.slice(0,size));
  }
  const w=fromRows(n,rows),total=w.reduce((s,v)=>s+v,0n);
  let feasible=false;
  for(let m=0;m<2**n&&!feasible;m++){
    let sub=0n; for(let j=0;j<n;j++) if(m&(1<<j)) sub+=w[j];
    feasible=2n*sub===total;
  }
  const prospective=solve(encode(w));
  ensure(prospective.decision===(feasible?'YES':'NO'),'brute oracle: '+test);
  if(feasible) yes++; else no++;
}
const clique=[];
for(let i=0;i<14;i++)for(let j=i+1;j<14;j++)clique.push([i,j]);
const widthGuard=solve(encode(fromRows(14,clique)));
ensure(widthGuard.decision==='DEFER'&&widthGuard.blockedWidth===13,'width guard');
for(const weights of [[2n,2n],Array(8).fill(1n)]){
  ensure(solve(encode(weights)).decision==='DEFER','digit guard');
}
for(const malformed of [null,'{','{}','{"weights_hex":["0xzz"]}']){
  ensure(solve(malformed).decision==='DEFER','input guard');
}
const timeGuard=solve(encode(Array(12000).fill(0n)));
ensure(timeGuard.decision==='DEFER'&&timeGuard.reason==='time budget','time guard');
const times=ids.map(()=>[]);
for(let r=0;r<16;r++) for(let i=0;i<ids.length;i++){
  const j=(r%2===0?(i+r)%ids.length:(7-i+r)%ids.length);
  const v=solve(data[j]);
  ensure(v.decision===frozen[j].decision,'warm result mismatch');
  if(r>=2) times[j].push(v.ms);
}
const results=times.map((t,j)=>{
  const ordered=[...t].sort((a,b)=>a-b);
  return {id:ids[j], samples:t, median:(ordered[6]+ordered[7])/2,min:ordered[0],max:ordered[13]};
});
const compared=frozen.map(r=>{
  const truth=JSON.parse(fs.readFileSync(path.join(experiment,'evidence','archive_'+r.id+'.json'))).truth;
  const weights=JSON.parse(data[ids.indexOf(r.id)]).weights_hex.map(BigInt);
  if(r.decision==='YES'){
    ensure(new Set(r.witness).size===r.witness.length,'duplicate index');
    const selected=r.witness.reduce((s,i)=>s+weights[i],0n);
    ensure(2n*selected===weights.reduce((s,v)=>s+v,0n),'independent witness check');
  }
  return {id:r.id,truth,decision:r.decision,match:r.decision===truth};
});
const out = {node:process.version, scope:'one shared Node process, after two warm runs per case, 14 retained per case, round-robin forward/reverse; in-memory raw JSON parse through decision and witness checking; excludes file I/O and process start', results, bruteChecks:{yes,no}, widthGuard,timeGuard,compared};
fs.writeFileSync(path.join(__dirname,'replay-validation.json'),JSON.stringify(out,null,2));
console.log(JSON.stringify({...out,results:results.map(({samples,...r})=>r)}));

