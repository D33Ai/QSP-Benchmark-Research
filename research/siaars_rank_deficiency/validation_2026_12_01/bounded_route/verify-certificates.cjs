// Independent certificate replay. The solver is never imported or invoked.
const fs=require('node:fs'), path=require('node:path');
const fail=reason=>{throw Error(reason);};
const flag=process.argv.indexOf('--experiment');
let root=flag<0?__dirname:path.resolve(process.argv[flag+1]);
while(!fs.existsSync(path.join(root,'data/inputs/archive_i014.json'))){
  const p=path.dirname(root);
  if(flag>=0||p===root) fail('Pass --experiment <dataset directory>.');
  root=p;
}
const listed=JSON.parse(fs.readFileSync(path.join(__dirname,'certificates.json')));
function verify(weights, record){
  if(record.decision==='YES'){
    const indices=new Set(record.witness);
    if(indices.size!==record.witness.length||[...indices].some(i=>!Number.isInteger(i)||i<0||i>=weights.length))fail('bad witness index');
    return weights.reduce((s,w,i)=>s+(indices.has(i)?w:-w),0n)===0n;
  }
  if(record.decision!=='NO') return false;
  const octal=weights.map(w=>w.toString(8).split('').reverse().join(''));
  if(octal.some(w=>/[^01]/.test(w))) return false;
  const positions=Array.from({length:Math.max(0,...octal.map(s=>s.length))},(_,d)=>weights.map((_,i)=>i).filter(i=>octal[i][d]==='1'));
  if(positions.some(row=>row.length>7))return false;
  if(record.oddRow!==undefined)return Number.isInteger(record.oddRow)&&positions[record.oddRow]?.length%2===1;
  if(positions.some(row=>row.length%2))return false;
  // Each relation accepts strings in scope order. Existential elimination tries both
  // values of one variable for each assignment of its surviving neighbors.
  let relations=positions.filter(r=>r.length).map(scope=>({
    scope, accept:s=>[...s].filter(c=>c==='1').length===scope.length/2
  }));
  const order=record.eliminationOrder;
  if(!Array.isArray(order)||new Set(order).size!==order.length)return false;
  for(const v of order){
    if(!Number.isInteger(v)||v<0||v>=weights.length)return false;
    const bucket=relations.filter(r=>r.scope.includes(v));
    relations=relations.filter(r=>!r.scope.includes(v));
    const scope=[...new Set(bucket.flatMap(r=>r.scope))].filter(i=>i!==v);
    if(scope.length>12)return false;
    const allowed=new Set();
    for(let n=0;n<2**scope.length;n++){
      const s=scope.length?n.toString(2).padStart(scope.length,'0'):'';
      const set=new Map(scope.map((variable,i)=>[variable,s[i]]));
      for(const choice of ['0','1']){
        set.set(v,choice);
        if(bucket.every(r=>r.accept(r.scope.map(x=>set.get(x)).join('')))){allowed.add(s);break;}
      }
    }
    if(allowed.size===0)return v===order.at(-1);
    if(scope.length)relations.push({scope,accept:s=>allowed.has(s)});
  }
  return false;
}
for(const row of listed){
  const raw=JSON.parse(fs.readFileSync(path.join(root,'data/inputs','archive_'+row.id+'.json')));
  if(!verify(raw.weights_hex.map(BigInt),row))fail('certificate failed for '+row.id);
  console.log(row.id+' '+row.decision+' verified');
}

