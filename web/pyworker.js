// Runs the optimizer (the same Python as the local app) and hands simulations to a pool of workers.
import {loadPyodide} from '../vendor/pyodide/pyodide.mjs';
const root=new URL('../',import.meta.url).href;
const SRC=['__init__','average','roster','profiles','build','optimizer','artifacts','energy','service','browser'].map(f=>'gto/'+f+'.py').concat(['game','bosses','clears','benchmarks'].map(f=>'data/'+f+'.json'));
const LIMIT=120000, size=Math.min(22,Math.max(1,(navigator.hardwareConcurrency||4)-2));
let module,py,web,queue=[],pool=[];
const say=t=>postMessage({loading:t});

function spawn(){return new Promise((ok,no)=>{const w=new Worker(new URL('simworker.js',import.meta.url));const s={w,job:null,timer:0,up:false};
  w.onmessage=e=>{if(e.data.ready){s.up=true;ok(s);feed()}else if(e.data.fatal){no(Error(e.data.fatal))}else finish(s,e.data.r)};
  w.onerror=e=>{e.preventDefault?.();if(!s.up)return no(Error(e.message||'The simulator could not start.'));replace(s,'the simulator crashed on this team')};
  w.postMessage({module});pool.push(s)})}
function replace(s,why){const job=s.job;clearTimeout(s.timer);s.w.terminate();pool=pool.filter(x=>x!==s);s.job=null;job?.done(JSON.stringify({id:'',err:why,dps:0,chars:[]}));spawn().catch(()=>{})}
function finish(s,r){clearTimeout(s.timer);const j=s.job;s.job=null;j?.done(r);feed()}
function feed(){for(const s of pool){if(!s.up||s.job)continue;const j=queue.shift();if(!j)return;s.job=j;s.timer=setTimeout(()=>replace(s,'this rotation never finishes'),LIMIT);s.w.postMessage({n:0,job:j.text,shatter:j.shatter})}}
function batch(text,shatter,tick){const cfgs=JSON.parse(text);let left=cfgs.length,out=Array(left);
  return new Promise(ok=>{cfgs.forEach((cfg,i)=>queue.push({shatter,text:JSON.stringify({id:String(i),cfg}),done:r=>{out[i]=r;left--;if(left%10===0||!left)tick(cfgs.length-left);if(!left)ok('['+out.join(',')+']')}}));feed()})}
function drop(){const q=queue;queue=[];q.forEach(j=>j.done('{"err":"stopped","dps":0,"chars":[]}'))}

const ready=(async()=>{
  say('Loading the simulator');
  const wasm=(async()=>{const r=await fetch(root+'engine/web/sim.wasm.gz',{cache:'no-cache'});if(!r.ok)throw Error('The simulator could not be downloaded.');
    module=await WebAssembly.compile(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())})();
  const files=Promise.all(SRC.map(async f=>{const r=await fetch(root+f,{cache:'no-cache'});if(!r.ok)throw Error(f+' could not be downloaded.');return[f,await r.text()]}));
  py=await loadPyodide({indexURL:root+'vendor/pyodide/'});
  py.FS.mkdirTree('/app/gto');py.FS.mkdirTree('/app/data');
  for(const[f,t]of await files)py.FS.writeFile('/app/'+f,t);
  await wasm;await spawn();for(let i=1;i<size;i++)spawn().catch(()=>{});
  py.globals.set('js_batch',batch);
  web=py.runPython("import sys; sys.path.insert(0,'/app')\nfrom gto.browser import Web\nWeb(js_batch)");
})();
onmessage=async e=>{const{id,path,body}=e.data;try{await ready;if(path==='stop'){web.call('stop','');drop();return postMessage({id,r:'{}'})}postMessage({id,r:web.call(path,body||'')})}catch(x){postMessage({id,error:String(x.message||x).slice(-400)})}};
