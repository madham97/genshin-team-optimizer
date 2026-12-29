// On GitHub Pages there is no server, so everything runs in this browser tab. The local app skips this file's work.
(()=>{'use strict';
if(location.pathname==='/'&&/^(127\.0\.0\.1|localhost)$/.test(location.hostname))return;
const w=new Worker('pyworker.js',{type:'module'}),wait=new Map();let n=0;
w.onmessage=e=>{const d=e.data;if(d.loading){const m=document.querySelector('#main');if(!m.children.length)m.textContent=d.loading+'. The first visit takes a little longer.';return}
  const p=wait.get(d.id);wait.delete(d.id);if(!p)return;if(d.error)return p[1](Error(d.error));const r=JSON.parse(d.r);r.__error?p[1](Error(r.__error)):p[0](r)};
w.onerror=()=>{for(const p of wait.values())p[1](Error('This browser could not start the optimizer. Try a current Chrome, Edge or Firefox.'));wait.clear()};
const call=(path,body)=>new Promise((a,b)=>{const id=++n;wait.set(id,[a,b]);w.postMessage({id,path,body})});
// the roster stays in this browser
const db=f=>new Promise((ok,no)=>{const o=indexedDB.open('team-optimizer',1);o.onupgradeneeded=()=>o.result.createObjectStore('kv');o.onerror=()=>no(o.error);o.onsuccess=()=>{const t=o.result.transaction('kv','readwrite'),q=f(t.objectStore('kv'));t.oncomplete=()=>{ok(q.result);o.result.close()};t.onerror=()=>no(t.error)}});
window.browserApi=async(url,body)=>{const u=new URL(url,location.origin),path=u.pathname.split('/').pop();
  if(path==='state'){let saved;try{saved=await db(s=>s.get('roster'))}catch{}
    if(saved)try{return await call('import',saved)}catch{}return call('state')}
  const text=path==='job'?JSON.stringify({id:u.searchParams.get('id')}):body?JSON.stringify(body):'';
  const r=await call(path,text);
  if(path==='import')try{await db(s=>s.put(text,'roster'))}catch{}
  return r};
window.forgetRoster=()=>db(s=>s.delete('roster'));
})();
