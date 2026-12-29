// One simulator. Runs one team at a time.
importScripts('../engine/web/wasm_exec.js');
self.teamReady=()=>postMessage({ready:true});
onmessage=async e=>{const d=e.data;
  if(d.module){try{const go=new Go();go.run(await WebAssembly.instantiate(d.module,go.importObject))}catch(x){postMessage({fatal:String(x)})}return}
  teamRun(d.job,d.shatter,r=>postMessage({n:d.n,r}))};
