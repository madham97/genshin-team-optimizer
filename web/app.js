'use strict';
let S=null, tab='three', jobId=null;
const $=s=>document.querySelector(s), main=$('#main');
const el=(t,a={},...k)=>{const e=document.createElement(t);for(const[x,v]of Object.entries(a)){if(v==null||v===false)continue;if(x==='class')e.className=v;else if(x.startsWith('on'))e.addEventListener(x.slice(2),v);else if(x==='value')e.value=v;else if(x==='checked')e.checked=v;else if(v===true)e.setAttribute(x,'');else e.setAttribute(x,v)}e.append(...k.flat().filter(c=>c!=null&&c!==false));return e};
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}}, keep=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{}};
const num=n=>Math.round(n).toLocaleString('en-US'), pct=n=>(n*100).toFixed(1)+'%';
const ST={hp:'HP',atk:'ATK',def:'DEF',hp_:'HP%',atk_:'ATK%',def_:'DEF%',eleMas:'EM',enerRech_:'ER',critRate_:'CRIT Rate',critDMG_:'CRIT DMG',heal_:'Healing',physical_dmg_:'Physical DMG'};
const stat=k=>ST[k]||k.replace('_dmg_','').replace(/^./,c=>c.toUpperCase())+' DMG';
const SLOT={flower:'Flower',plume:'Plume',sands:'Sands',goblet:'Goblet',circlet:'Circlet'};
const ORDER=Object.keys(SLOT);
let teams=load('teams',null), opts=Object.assign({ping:80,level:100,resist:10,targets:1,duration:100,shatter:true,quests:true,weapons:false,minLevel:80,sustain:true},load('opts',{}));
let sug=load('sug',{carry:null,must:[],exclude:[]}), three=Object.assign({mode:'sim',carries:[],exclude:[],goal:'bosses'},load('three',{})), results=load('results',{compare:null,suggest:null,three:null}), proven=null;
let lim=Object.assign({chars:{},never:[]},load('lim',{}));      // build limits: {character: {er, cr, sets, mains, weapon, locks}} and pieces nobody may use
const saveAll=()=>{keep('lim',lim);keep('teams',teams);keep('opts',opts);keep('sug',sug);keep('three',three)};
const C=k=>S.roster.chars.find(c=>c.key===k);
async function api(p,b){if(window.browserApi)return window.browserApi(p,b);const r=await fetch(p,b?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:{});const j=await r.json();if(!r.ok)throw Error(j.error||'Something went wrong');return j}

const TABS=[['three','Three teams'],['compare','Compare teams'],['suggest','Find teammates'],['limits','Build limits'],['proven','Proven clears'],['settings','Settings']];
function draw(){
  $('#tabs').replaceChildren(...(S.roster?TABS.map(([k,n])=>el('button',{role:'tab','aria-selected':String(tab===k),onclick:()=>{tab=k;draw()}},n)):[]));
  $('#rosterBtn').textContent=S.roster?`${S.roster.chars.length} characters, ${S.roster.artifacts} usable artifacts`:'';
  $('#rosterBtn').onclick=()=>{tab='roster';draw()};
  main.replaceChildren();
  ({three:vThree,compare:vCompare,suggest:vSuggest,limits:vLimits,proven:vProven,settings:vSettings,roster:vRoster})[S.roster?tab:'roster']();
  saveAll();
}
const head=(t,p)=>main.append(el('h2',{},t),el('p',{class:'lead'},p));
const dot=e=>el('i',{class:'dot '+e,title:e});
const toggle=(name,key,o=opts)=>el('label',{class:'check'},el('input',{type:'checkbox',checked:o[key],onchange:e=>{o[key]=e.target.checked;saveAll()}}),name);
const field=(n,...k)=>el('label',{class:'field'},n,...k);

function vRoster(){
  head('Your roster',window.browserApi?'Everything is read from a Genshin Optimizer export. It stays in this browser and is never uploaded.':'Everything is read from a Genshin Optimizer export and stays on this computer.');
  const f=el('input',{type:'file',accept:'.json,application/json',hidden:true,onchange:e=>e.target.files[0]&&take(e.target.files[0])});
  const msg=el('p',{class:'dim',role:'status'});
  const take=async file=>{msg.textContent='Reading '+file.name;try{const before=S.roster?.chars.map(c=>c.key);S=await api('/api/import',JSON.parse(await file.text()));proven=null;fitRoster(before);tab='three';draw()}catch(e){msg.textContent=e instanceof SyntaxError?'That file is not a JSON export. Pick the file that Genshin Optimizer downloaded.':e.message}};
  main.append(el('div',{class:'card drop',ondragover:e=>{e.preventDefault();e.currentTarget.classList.add('over')},ondragleave:e=>e.currentTarget.classList.remove('over'),ondrop:e=>{e.preventDefault();e.currentTarget.classList.remove('over');e.dataTransfer.files[0]&&take(e.dataTransfer.files[0])}},
    el('h3',{},'Drop your Genshin Optimizer export here'),el('p',{class:'dim',style:'margin:6px 0 14px'},'or'),el('button',{class:'main',onclick:()=>f.click()},S.roster?'Choose a newer export':'Choose the file'),f,msg),
   el('div',{class:'card'},el('h3',{},'How to get the file'),el('ol',{},el('li',{},'Open Genshin Optimizer in the browser that has your data.'),el('li',{},'Go to Settings.'),el('li',{},'Under Database, press Download on your active database.')),el('p',{class:'dim'},'Export again whenever your gear changes.'+(window.browserApi?'':' Your previous roster is kept as data/roster.previous.json.'))));
  if(S.roster){const no=S.roster.chars.filter(c=>!c.sim).map(c=>c.name);main.append(el('div',{class:'card'},el('p',{},`${S.roster.chars.length} characters, ${S.roster.weapons} weapons, ${S.roster.artifacts} of ${S.roster.total} artifacts at level ${S.roster.artifactLevel} or higher.${S.roster.artifactLevel<16?' Lower levels are included because you have few at 16 or higher.':''}`),no.length?el('p',{class:'dim'},'No simulator model yet: '+no.join(', ')+'.'):null,window.browserApi?el('button',{style:'margin-top:10px',onclick:async()=>{await window.forgetRoster();location.reload()}},'Remove my roster from this browser'):null))}
}
function firstTeams(){teams=S.roster.starters.map(t=>({name:t.name,gear:'best',members:t.members.map((k,i)=>({key:k,carry:i===0}))}));if(!teams.length)teams=[{name:'Team 1',gear:'best',members:[]}]}
// A newer export of the same account keeps every choice. Another account starts fresh instead of asking for characters it does not have.
function fitRoster(before=[]){const own=k=>C(k)?.sim,r=S.roster;
  if(before.some(k=>!C(k))||!three.carries.every(own)){three.carries=[];three.exclude=[];Object.assign(sug,{carry:null,must:[],exclude:[]});teams=null;lim={chars:{},never:[]};opts.minLevel=r.minLevel;results={compare:null,suggest:null,three:null};keep('results',results)}
  if(!teams?.length)firstTeams();
  if(!three.carries.length||three.carries.length<3&&r.picks.length>2)three.carries=[...r.picks];
  if(r.chars.filter(c=>c.sim&&c.level>=opts.minLevel).length<16)opts.minLevel=Math.min(opts.minLevel,r.minLevel)}
const trustTag=c=>c?.trust==='low'?el('span',{class:'tag bad',title:c.trustNote},'Undervalued'):c?.trust==='rough'?el('span',{class:'tag mid',title:c.trustNote},'Rough'):c?.trust==='checked'?el('span',{class:'tag good',title:'Compared with many real boss clears'},'Checked'):c?.trust?el('span',{class:'tag',title:'Not compared with real boss clears yet'},'Not checked'):null;

// ---- character picker
let pickCb=null,pickFilter=null,pickEle='';
function pick(cb,filter){pickCb=cb;pickFilter=filter;pickEle='';$('#q').value='';drawPick();$('#picker').showModal();$('#q').focus()}
function drawPick(){const q=$('#q').value.toLowerCase();
  $('#eles').replaceChildren(el('div',{class:'chips'},['','pyro','hydro','cryo','electro','anemo','geo','dendro'].map(e=>el('button',{class:'chip','aria-pressed':String(pickEle===e),onclick:()=>{pickEle=e;drawPick()}},e?dot(e):null,e||'All'))));
  $('#grid').replaceChildren(...S.roster.chars.filter(c=>c.sim&&(!pickFilter||pickFilter(c))&&(!pickEle||c.ele===pickEle)&&c.name.toLowerCase().includes(q)).map(c=>el('button',{onclick:()=>{$('#picker').close();pickCb(c.key)}},el('span',{class:'name'},dot(c.ele),el('span',{},c.name)),el('small',{},`Level ${c.level}, C${c.cons}`))))}
$('#q').oninput=drawPick;$('#closePick').onclick=()=>$('#picker').close();
$('#q').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();$('#grid button')?.click()}};

// ---- compare
function slot(t,i){const m=t.members[i];
  if(!m)return el('div',{class:'slot empty'},el('button',{onclick:()=>pick(k=>{const c=C(k);t.members.push({key:k,carry:c.carry&&!t.members.some(x=>x.carry)});draw()},c=>!t.members.some(x=>x.key===c.key))},'Add character'));
  const c=C(m.key);if(!c)return el('div',{class:'slot'},el('span',{},m.key+' is not in this roster'),el('button',{onclick:()=>{t.members.splice(i,1);draw()}},'Remove'));
  const rot=m.carry?(c.rotCarry||c.rotSupport):(c.rotSupport||c.rotCarry);
  return el('div',{class:'slot'},el('div',{class:'row between',style:'flex-wrap:nowrap'},el('div',{class:'name'},dot(c.ele),el('span',{title:c.name},c.name)),el('button',{class:'quiet small',style:'padding:2px 6px','aria-label':'Remove '+c.name,onclick:()=>{t.members.splice(i,1);draw()}},'Remove')),
    el('label',{class:'check small'},el('input',{type:'radio',name:'f'+teams.indexOf(t),checked:m.carry,onchange:()=>{t.members.forEach(x=>{x.carry=x===m;delete x.rotation});draw()}}),'Main on-field'),
    el('details',{open:!!(m.sets||m.weapon!=null||m.rotation)},el('summary',{},'Weapon, set and rotation'),el('div',{style:'display:grid;gap:8px'},
      field('Weapon',el('select',{onchange:e=>{e.target.value===''?delete m.weapon:m.weapon=+e.target.value;saveAll()}},el('option',{value:''},'Equipped one'),c.weapons.map(w=>el('option',{value:w.id,selected:m.weapon===w.id},w.label)))),
      field('Artifact set',el('select',{onchange:e=>{e.target.value?m.sets=[e.target.value]:delete m.sets;saveAll()}},el('option',{value:''},'Best usual set'),Object.entries(S.sets).sort((a,b)=>a[1].localeCompare(b[1])).map(([k,n])=>el('option',{value:k,selected:m.sets?.[0]===k},n)))),
      field('Rotation',el('input',{type:'text',value:m.rotation||'',placeholder:rot||'E | Q',onchange:e=>{const v=e.target.value.trim();v?m.rotation=v:delete m.rotation;saveAll()}})))))}
function vCompare(){
  head('Compare teams','Build any teams you like. All buffs, reactions and energy are simulated. Each team can use your best gear, so a piece may appear in two teams unless you say otherwise.');
  teams.forEach((t,n)=>main.append(el('section',{class:'card'},el('div',{class:'row between'},el('input',{type:'search',value:t.name,'aria-label':'Team name',style:'font-weight:600',onchange:e=>{t.name=e.target.value||'Team';saveAll()}}),
    el('div',{class:'row'},el('select',{'aria-label':'Artifacts',onchange:e=>{t.gear=e.target.value;saveAll()}},el('option',{value:'best',selected:t.gear!=='equipped'},'Find the best artifacts'),el('option',{value:'equipped',selected:t.gear==='equipped'},'Use equipped artifacts')),
      el('button',{class:'quiet',onclick:()=>{teams.splice(n+1,0,{...structuredClone(t),name:t.name+' copy'});draw()}},'Duplicate'),el('button',{class:'quiet',onclick:()=>{teams.splice(n,1);draw()}},'Delete'))),
    el('div',{class:'slots'},[0,1,2,3].map(i=>slot(t,i))))));
  opts.share??=true;const note=limitNote(Object.keys(lim.chars));if(note)main.append(note);
  main.append(el('div',{class:'row'},el('button',{onclick:()=>{teams.push({name:'Team '+(teams.length+1),gear:'best',members:[]});draw()}},'Add team'),
    el('button',{class:'main',disabled:!!jobId,onclick:()=>{const ts=teams.filter(t=>t.members.length);ts.length?run('compare',{teams:ts,share:opts.share,weapons:opts.weapons}):fail('Add at least one character first.')}},'Compare'),
    toggle('Teams may use the same artifacts','share'),toggle('Also try my other weapons','weapons')),el('div',{id:'out',style:'margin-top:24px'}));
  show('compare')}

// ---- suggest
const chips=(list,o,k)=>el('div',{class:'chips'},list.map(x=>el('button',{class:'chip','aria-label':'Remove '+C(x)?.name,onclick:()=>{o[k]=o[k].filter(y=>y!==x);draw()}},dot(C(x)?.ele),C(x)?.name||x,' ×')),el('button',{class:'chip',onclick:()=>pick(c=>{o[k]=[...new Set([...o[k],c])];draw()},c=>!o[k].includes(c.key)&&(k!=='carries'||c.carry))},'Add'));
function limits(){return el('div',{class:'row'},el('label',{class:'check'},'Lowest level to use',el('input',{type:'number',min:1,max:90,value:opts.minLevel,style:'width:76px',onchange:e=>{opts.minLevel=+e.target.value;saveAll()}})),toggle('Needs a healer or shield','sustain'),toggle('Also try my other weapons','weapons'))}
function vSuggest(){
  head('Find teammates','Pick who stays on the field. Every pairing of your characters is simulated, then the best teams get full artifact optimisation.');
  const c=sug.carry&&C(sug.carry);
  main.append(el('section',{class:'card',style:'display:grid;gap:14px'},el('div',{class:'row'},el('strong',{},'On-field character'),el('button',{class:'chip',onclick:()=>pick(k=>{sug.carry=k;sug.must=sug.must.filter(x=>x!==k);draw()},x=>x.carry)},c?dot(c.ele):null,c?c.name:'Choose')),c?carryNotes([c.key]):null,
    el('div',{class:'row'},el('strong',{},'Must include'),chips(sug.must,sug,'must')),el('div',{class:'row'},el('strong',{},'Leave out'),chips(sug.exclude,sug,'exclude')),limits(),limitNote(Object.keys(lim.chars)),
    el('div',{},el('button',{class:'main',disabled:!!jobId||!c,onclick:()=>sug.must.length>3?fail('Pick at most three characters to include.'):run('suggest',{...sug,minLevel:opts.minLevel,sustain:opts.sustain,weapons:opts.weapons})},'Find teams'))),el('div',{id:'out'}));
  show('suggest')}

// ---- build limits
const MAINS={sands:['atk_','hp_','def_','enerRech_','eleMas'],goblet:['atk_','hp_','def_','eleMas','pyro_dmg_','hydro_dmg_','cryo_dmg_','electro_dmg_','anemo_dmg_','geo_dmg_','dendro_dmg_','physical_dmg_'],circlet:['critRate_','critDMG_','atk_','hp_','def_','eleMas','heal_']};
// Locked pieces are remembered by what they look like, because their numbers change with every export. A piece that was levelled since is still found.
const snap=a=>({set:a.set,slot:a.slot,main:a.main,level:a.level,rarity:a.rarity,subs:a.subs});
function findPiece(x){const like=S.roster.pieces.filter(a=>a.set===x.set&&a.slot===x.slot&&a.main===x.main&&a.rarity===x.rarity),same=like.find(a=>a.level===x.level&&JSON.stringify(a.subs)===JSON.stringify(x.subs));if(same)return same;
  const grown=like.filter(a=>a.level>x.level&&x.subs.every(([k,v])=>a.subs.some(([j,w])=>j===k&&w>=v)));return grown.length===1?grown[0]:null}
const plain=s=>s.replace(/, level \d+$/,'');
const findWeapon=(c,label)=>c.weapons.find(w=>w.label===label)||c.weapons.find(w=>plain(w.label)===plain(label));
const L=k=>lim.chars[k]??={};
const pieceText=a=>`${S.sets[a.set]||a.set}, ${stat(a.main)}, level ${a.level} (${a.subs.map(([k,v])=>stat(k)+' '+v).join(', ')})`;
const same=(x,a)=>findPiece(x)?.id===a.id;
const lockedTo=a=>Object.keys(lim.chars).find(k=>(lim.chars[k].locks||[]).some(x=>same(x,a)));
const isNever=a=>lim.never.some(x=>same(x,a));
function unlock(a){for(const v of Object.values(lim.chars))if(v.locks)v.locks=v.locks.filter(x=>!same(x,a))}
function lock(k,a){unlock(a);lim.never=lim.never.filter(x=>!same(x,a));const l=L(k);l.locks=[...(l.locks||[]).filter(x=>x.slot!==a.slot),snap(a)]}
function limitText(k){const x=lim.chars[k];if(!x)return'';return[x.er?`ER at least ${x.er}%`:'',x.cr?`CRIT Rate at least ${x.cr}%`:'',x.sets?.length?x.sets.map(s=>S.sets[s]||s).join(' or '):'',...Object.entries(x.mains||{}).filter(([,m])=>m.length).map(([s,m])=>`${SLOT[s]}: ${m.map(stat).join(' or ')}`),x.weapon?'weapon locked':'',x.locks?.length?`${x.locks.length} artifact${x.locks.length>1?'s':''} locked`:''].filter(Boolean).join('; ')}
function sendLimits(){const chars={};for(const[k,x]of Object.entries(lim.chars)){const c=C(k);if(!c?.sim||!limitText(k))continue;
    const locks=(x.locks||[]).map(p=>{const a=findPiece(p);if(!a)throw Error(`${c.name}\u2019s locked ${p.slot} is not in this roster any more. Remove it under Build limits.`);return a.id});
    const w=x.weapon?findWeapon(c,x.weapon):null;if(x.weapon&&!w)throw Error(`The weapon locked to ${c.name} is not in this roster any more. Choose another under Build limits.`);
    chars[k]={er:x.er,cr:x.cr,sets:x.sets,mains:x.mains,locks,weapon:w?.id}}
  return{chars,never:lim.never.map(findPiece).filter(Boolean).map(a=>a.id)}}
function vLimits(){
  head('Build limits','Rules for how a character is built. They apply whenever artifacts are chosen for you, and are never quietly ignored: if one cannot be met, you are told which.');
  for(const k of Object.keys(lim.chars)){const c=C(k);if(!c)continue;const x=lim.chars[k];
    const n=(name,key,max,ph)=>field(name,el('input',{type:'number',min:0,max,value:x[key]||'',placeholder:ph,'aria-label':`${c.name}: ${name}`,style:'width:120px',onchange:e=>{const v=Math.min(max,Math.max(0,+e.target.value||0));v?x[key]=v:delete x[key];e.target.value=v||'';saveAll()}}));
    main.append(el('section',{class:'card',style:'display:grid;gap:14px'},el('div',{class:'row between'},el('h3',{class:'name'},dot(c.ele),el('span',{},c.name)),el('button',{class:'quiet',onclick:()=>{delete lim.chars[k];draw()}},'Remove limits')),
      el('div',{class:'row'},n('Energy Recharge at least (%)','er',400,'No minimum'),n('CRIT Rate at least (%)','cr',100,'No minimum'),
        field('Weapon',el('select',{'aria-label':c.name+': weapon',onchange:e=>{if(e.target.value){for(const o of Object.keys(lim.chars))if(o!==k&&C(o)&&lim.chars[o].weapon&&String(findWeapon(C(o),lim.chars[o].weapon)?.id)===e.target.value)delete lim.chars[o].weapon;x.weapon=c.weapons.find(w=>String(w.id)===e.target.value).label}else delete x.weapon;draw()}},el('option',{value:''},'Not locked'),c.weapons.map(w=>el('option',{value:w.id,selected:!!x.weapon&&findWeapon(c,x.weapon)?.id===w.id},w.label))))),
      el('div',{class:'row'},el('strong',{},'Allowed 4-piece sets'),el('div',{class:'chips'},(x.sets||[]).map(s=>el('button',{class:'chip','aria-label':'Remove '+S.sets[s],onclick:()=>{x.sets=x.sets.filter(y=>y!==s);draw()}},S.sets[s]||s,' \u00d7')),
        el('select',{'aria-label':c.name+': add an allowed set',onchange:e=>{x.sets=[...new Set([...(x.sets||[]),e.target.value])];draw()}},el('option',{value:''},x.sets?.length?'Add another':'Any'),Object.entries(S.sets).sort((a,b)=>a[1].localeCompare(b[1])).map(([s,m])=>el('option',{value:s},m))))),
      Object.entries(MAINS).map(([s,ms])=>el('div',{class:'row'},el('strong',{},SLOT[s]),el('div',{class:'chips'},ms.map(m=>{const on=x.mains?.[s]?.includes(m);return el('button',{class:'chip','aria-pressed':String(!!on),onclick:()=>{x.mains??={};x.mains[s]=on?x.mains[s].filter(y=>y!==m):[...(x.mains[s]||[]),m];draw()}},stat(m))})),x.mains?.[s]?.length?null:el('span',{class:'dim small'},'Usual main stats'))),
      el('details',{open:!!x.locks?.length},el('summary',{},'Locked artifacts'),el('div',{style:'display:grid;gap:8px;margin-top:8px'},ORDER.map(s=>{const cur=(x.locks||[]).find(p=>p.slot===s),at=cur&&findPiece(cur);
        return field(SLOT[s],el('select',{'aria-label':`${c.name}: locked ${s}`,style:'max-width:100%',onchange:e=>{x.locks=(x.locks||[]).filter(p=>p.slot!==s);const a=S.roster.pieces.find(a=>String(a.id)===e.target.value);if(a)lock(k,a);draw()}},cur&&!at?el('option',{value:'gone',selected:true},'Not in this roster any more'):null,el('option',{value:'',selected:!cur},'Not locked'),
          S.roster.pieces.filter(a=>a.slot===s).sort((a,b)=>(b.location===k)-(a.location===k)||(S.sets[a.set]||a.set).localeCompare(S.sets[b.set]||b.set)||b.level-a.level).map(a=>el('option',{value:a.id,selected:at?.id===a.id},(a.location===k?'Equipped: ':'')+pieceText(a)))))})))))}
  main.append(el('div',{class:'row'},el('button',{class:Object.keys(lim.chars).some(C)?'':'main',onclick:()=>pick(k=>{L(k);draw()},c=>!lim.chars[c.key])},'Add a character')));
  const gone=lim.never.filter(findPiece);
  main.append(el('section',{class:'card',style:'margin-top:16px'},el('h3',{},'Artifacts nobody may use'),gone.length?null:el('p',{class:'dim'},'None. Open \u201cArtifacts and damage\u201d on a result to add pieces here or to lock them to a character.'),
    gone.map(x=>{const a=findPiece(x);return el('div',{class:'row between',style:'padding:6px 0'},el('span',{class:'small'},`${SLOT[a.slot]}: ${pieceText(a)}`),el('button',{class:'quiet small',onclick:()=>{lim.never=lim.never.filter(y=>y!==x);draw()}},'Allow again'))})),
   el('p',{class:'dim small'},'Energy Recharge and CRIT Rate are the values shown on a result. Bonuses that only work in combat are not counted. \u201cUse equipped artifacts\u201d ignores these limits. A weapon or set chosen for one team under Compare teams goes before the ones here.'))}
const limitNote=ks=>{const on=ks.filter(k=>C(k)&&limitText(k));return on.length||lim.never.some(findPiece)?el('p',{class:'small'},el('strong',{},'Build limits are on: '),on.map(k=>`${C(k).name} (${limitText(k)})`).concat(lim.never.filter(findPiece).length?[`${lim.never.filter(findPiece).length} artifact(s) never used`]:[]).join('. ')+'. ',el('button',{class:'quiet small',onclick:()=>{tab='limits';draw()}},'Change')):null};
function pieceButtons(c,a){const p=S.roster.pieces.find(x=>x.id===a.id&&x.set===a.set&&x.slot===a.slot&&x.main===a.main);if(!p)return null;const mine=lockedTo(p)===c.key,no=isNever(p),redo=e=>{saveAll();e.target.closest('.row').replaceWith(pieceButtons(c,a))};
  return el('span',{class:'row',style:'gap:6px;margin-top:4px'},el('button',{class:'quiet small','aria-pressed':String(mine),onclick:e=>{mine?unlock(p):lock(c.key,p);redo(e)}},mine?'Unlock':'Lock to '+c.name),el('button',{class:'quiet small','aria-pressed':String(no),onclick:e=>{if(no)lim.never=lim.never.filter(x=>!same(x,p));else{unlock(p);lim.never.push(snap(p))}redo(e)}},no?'Allow again':'Never use'))}

// ---- three teams
function carryNotes(ks){const cs=ks.map(C).filter(c=>c&&c.trust!=='checked');return cs.length?el('div',{class:'small',style:'display:grid;gap:4px'},cs.map(c=>el('div',{class:'row',style:'gap:8px'},el('strong',{},c.name),trustTag(c),el('span',{class:'dim'},c.trustNote||'Nobody has compared this character\u2019s numbers with real boss clears yet.')))):null}
function vThree(){
  head('Three teams for Stygian Onslaught','Nobody and no artifact is used twice. Each team is matched to a Dire boss.');
  const mode=(v,t,d)=>el('label',{class:'check',style:'align-items:flex-start'},el('input',{type:'radio',name:'mode',style:'margin-top:5px',checked:three.mode===v,onchange:()=>{three.mode=v;draw()}}),el('span',{},el('strong',{},t),el('br'),el('span',{class:'dim'},d)));
  main.append(el('section',{class:'card',style:'display:grid;gap:14px'},mode('sim','Best plan from my whole roster','Shares supports between the three teams so that the hardest fight gets as comfortable as possible. Recorded line-ups are preferred when it is close.'),
    mode('proven','Recorded line-ups only','Uses only teams that players have already cleared this season with, then fits your artifacts to them.'),
    three.mode==='sim'?el('div',{class:'row'},el('strong',{},'On-field characters'),chips(three.carries,three,'carries'),S.roster.picks.length&&String(three.carries)!==String(S.roster.picks)?el('button',{class:'quiet small',onclick:()=>{three.carries=[...S.roster.picks];draw()}},'Suggest from my account'):null):null,
    three.mode==='sim'?carryNotes(three.carries):null,
    el('div',{class:'row'},el('strong',{},'Leave out'),chips(three.exclude,three,'exclude')),
    three.mode==='sim'?el('div',{class:'row'},el('strong',{},'Aim for'),el('select',{onchange:e=>{three.goal=e.target.value;saveAll()}},el('option',{value:'bosses',selected:three.goal==='bosses'},'Clearing this season\u2019s bosses'),el('option',{value:'weakest',selected:three.goal==='weakest'},'The strongest weakest team'),el('option',{value:'total',selected:three.goal==='total'},'The highest total DPS'))):null,
    three.mode==='sim'?limits():toggle('Also try my other weapons','weapons'),limitNote(Object.keys(lim.chars)),
    el('div',{},el('button',{class:'main',disabled:!!jobId,onclick:()=>run('split',{...three,minLevel:opts.minLevel,sustain:opts.sustain,weapons:opts.weapons},'three')},'Build three teams'))),el('div',{id:'out'}));
  show('three')}

// ---- proven clears
async function vProven(){
  head('Proven clears you can field','Verified 7.3 Dire clears where you own all four characters. Weapon names are the short forms used in the source.');
  const box=el('div');main.append(box);if(!proven){box.append(el('p',{class:'dim'},'Loading'));proven=await api('/api/proven');if(tab!=='proven')return;box.replaceChildren()}
  for(const[b,rows]of Object.entries(proven.bosses)){const boss=S.bosses.bosses.find(x=>x.name===b);
    box.append(el('section',{class:'card'},el('h3',{},b),boss?el('p',{class:'dim'},`${num(boss.hp)} HP. ${boss.tip}`):null,rows.length?null:el('p',{},'None with your characters.'),
     rows.map(r=>el('div',{class:'row between',style:'border-top:1px solid var(--line);padding:10px 0'},el('div',{style:'flex:1;min-width:260px'},el('div',{class:'row'},r.team.map(x=>el('span',{class:'name',title:`C${x.cons}`},dot(x.ele),el('span',{},x.name)))),
       el('p',{class:'dim small'},r.team.map(x=>`C${x.cons}${x.weapon?' '+x.weapon:''}`).join(', ')+(r.time?`. Cleared in ${r.time}s`:'')),r.gaps.length?el('p',{class:'small'},r.gaps.join('. ')+'.'):null),
       el('span',{class:'tag '+(r.gaps.length?'mid':'good')},r.gaps.length?'You are a bit below it':'You match it'),el('span',{class:'tag'},r.tier+' investment'),
       el('button',{onclick:()=>{teams.push({name:b,gear:'best',members:r.team.map(x=>({key:x.key,carry:x.key===r.carry}))});tab='compare';draw();scrollTo(0,0)}},'Add to compare')))))}
  box.append(el('p',{class:'dim small'},'Sources: ',proven.sources.map((s,i)=>[i?', ':'',el('a',{href:s.url,target:'_blank',rel:'noopener'},s.name)]).flat()))}

// ---- settings
function vSettings(){
  head('Settings','These apply to every simulation.');
  if(window.browserApi)main.append(el('section',{class:'card'},el('p',{},'You are using the browser version. It gives the same results as the Windows version in the repository, but each simulation is about 7 times slower. Keep this tab in front while it works.')));
  const n=(name,k,min,max,help,step=1)=>field(name,el('input',{type:'number',min,max,step,value:opts[k],style:'max-width:140px',onchange:e=>{opts[k]=Math.min(max,Math.max(min,+e.target.value||0));e.target.value=opts[k];saveAll()}}),el('span',{class:'dim small',style:'color:var(--dim)'},help));
  main.append(el('section',{class:'card',style:'display:grid;gap:16px'},n('Ping (ms)','ping',0,500,'Added after every swap, skill and burst. High ping favours teams with fewer swaps.'),n('Enemy level','level',1,120,'Boss checks always use the Dire bosses\u2019 own level.'),n('Enemy resistance (%)','resist',-100,300,'10 is normal.'),n('Number of enemies','targets',1,5,''),n('Fight length (seconds)','duration',20,300,''),
    toggle('Count the CRIT Rate from Shattering Ice (two Cryo characters, only while the enemy is affected by Cryo)','shatter'),toggle('Character quest upgrades are unlocked (for example Yae Miko, Qiqi and Cyno)','quests')),
   el('section',{class:'card'},el('h3',{},'Rotation shorthand'),el('p',{class:'dim',style:'margin:6px 0'},'Used in the rotation box when you compare teams.'),el('p',{},el('code',{},'E'),' skill, ',el('code',{},'Eh'),' hold skill, ',el('code',{},'Q'),' burst if ready, ',el('code',{},'N3'),' three normals, ',el('code',{},'C'),' charged, ',el('code',{},'A'),' aimed, ',el('code',{},'D'),' dash, ',el('code',{},'J'),' jump, ',el('code',{},'P'),' plunge, ',el('code',{},'W30'),' wait 30 frames.'),
     el('p',{},'Put ',el('code',{},'|'),' between parts. A part starting with E or Q is skipped while it is on cooldown. Start a part with ',el('code',{},'!'),' to always play it. Example: ',el('code',{},'E | Q | ! N3 C N3 C'))),
   el('section',{class:'card'},el('h3',{},'How far to trust the numbers'),el('ul',{},el('li',{},'DPS comes from gcsim, which plays the fight hundreds of times. Use it to compare teams rather than as the exact number you will see.'),el('li',{},'Every result is the average of three fights with quicker and slower timing, so builds that need perfect timing do not win.'),el('li',{},'Artifacts are chosen for team DPS. Off-field characters are tried with both damage and support builds. Shields and healing do not count towards DPS, so near-ties can be decided by those.'),el('li',{},'Tsaritsa, Danica, Silverdawn, Torrents of Spring and Epochal Advent are not in gcsim yet. I added them from game data with estimated animation timing. Teams with them are marked as estimates.'),el('li',{},'Checked against recorded runs on mhydps.cn with equal gear, strong players land about 1.3 to 1.5 times above the simulator. Boss times were compared with real clears for Tsaritsa and Sandrone. Mavuika, Mualani, Varka, Varesa, Mizuki, Zibai, Arlecchino and Wriothesley are undervalued, so do not use their boss times.'),el('li',{},'Boss clear times are rough. Boss numbers can be edited in data/bosses.json.'))))}

// ---- results
const COL=['#4f7be0','#d98032','#3f9c74','#a765c4'];
function show(k){const o=$('#out');if(!o)return;const r=results[k];o.replaceChildren();if(!r)return;if(r.fail){o.append(el('div',{class:'card error',role:'alert'},r.fail));return}
  const ts=k==='three'?r.teams:[...r.teams].sort((a,b)=>b.dps-a.dps),top=Math.max(...ts.map(t=>t.dps));
  o.append(el('h2',{},'Results'),el('p',{class:'lead'},`${r.seconds?`${num(r.sims)} setups simulated in ${r.seconds} seconds.`:''}`));
  if(ts.length>1)o.append(el('section',{class:'card'},ts.map(t=>el('div',{class:'rank'},el('span',{},t.name),el('div',{class:'track',role:'img','aria-label':t.chars.map(c=>c.name+' '+num(c.dps)).join(', ')},[...t.chars].sort((a,b)=>b.dps-a.dps).map((c,i)=>el('i',{style:`width:${c.dps/top*100}%;background:${COL[i]}`,title:`${c.name}: ${num(c.dps)}`}))),el('strong',{class:'num'},num(t.dps))))));
  ts.forEach(t=>o.append(card(t,k)))}
function card(t,k){const rk=[...t.chars].sort((a,b)=>b.dps-a.dps);return el('section',{class:'card'},el('div',{class:'row between'},el('div',{},el('h3',{},t.name),el('div',{class:'row',style:'margin-top:4px'},el('span',{class:'dps'},num(t.dps)),el('span',{class:'dim'},'team DPS'),t.low?el('span',{class:'dim small',title:'The lowest of three simulated timings, from quick to slow play'},`at least ${num(t.low)} with slower timing`):null,t.estimate?el('span',{class:'tag mid',title:'Uses characters or gear that gcsim does not have yet'},'Estimate'):el('span',{class:'tag'},'Full simulation'),t.sustain?null:el('span',{class:'tag bad'},'No healer or shield'),trustTag(C(t.chars.find(c=>c.carry)?.key)))),
    k==='compare'?null:el('button',{onclick:()=>{teams.push({name:t.name,gear:'best',members:t.chars.map(c=>({key:c.key,carry:c.carry,weapon:c.weapon?.id}))});tab='compare';draw()}},'Add to compare')),
   t.recorded?.length?el('p',{class:'small',style:'margin-top:8px'},el('strong',{},'Record runs with these four: '),t.recorded.map(x=>`${num(x.dps)} (${x.cons})`).slice(0,3).join('; ')+'. Strong players reach about 1.3 to 1.5 times the simulated number.'):null,
   t.gaps?.length?el('p',{class:'small',style:'margin-top:8px'},'Compared to the recorded clear: '+t.gaps.join('. ')+'.'):null,
   el('div',{class:'members'},t.chars.map(c=>el('div',{class:'mem',style:`border-color:${COL[rk.indexOf(c)]}`},el('div',{class:'row between',style:'flex-wrap:nowrap'},el('span',{class:'name'},dot(c.ele),el('span',{title:c.name},c.name)),el('span',{class:'num'},num(c.dps))),
     el('p',{class:'small'},c.sets),el('p',{class:'dim small'},c.weapon?`${c.weapon.name} R${c.weapon.refine}`:'No weapon'),
     el('p',{class:'small'},`CRIT ${pct(c.stats.critRate_)} / ${pct(c.stats.critDMG_)}, ER ${pct(c.stats.enerRech_)}`+(c.stats.eleMas>40?`, EM ${num(c.stats.eleMas)}`:'')),c.limits?el('p',{class:'small'},el('span',{class:'tag good',title:c.limits},'Limits met')):null,
     el('p',{class:'small'},el('span',{class:'dim'},c.carry?'On field ':'Rotation '),el('code',{},c.rotation.includes('`')?'Custom script':c.rotation)),
     el('details',{},el('summary',{},'Artifacts and damage'),el('ul',{},[...c.artifacts].sort((a,b)=>ORDER.indexOf(a.slot)-ORDER.indexOf(b.slot)).map(a=>el('li',{},el('strong',{},`${SLOT[a.slot]}: ${stat(a.main)}`),el('br'),a.setName,el('br'),el('span',{class:'dim'},a.subs.map(([k,v])=>`${stat(k)} ${v}`).join(', ')),a.location&&a.location!==c.key?el('span',{class:'dim'},el('br'),'Now on '+(C(a.location)?.name||a.location)):null,pieceButtons(c,a))),
       c.abils.map(([n,d])=>el('li',{class:'row between'},el('span',{},n),el('span',{class:'num'},num(d))))))))),
   C(t.chars.find(c=>c.carry)?.key)?.trust==='low'?el('p',{class:'small',style:'margin-top:10px'},el('strong',{},'Do not judge this team by these times. '),C(t.chars.find(c=>c.carry).key).trustNote):null,
   t.bossCheck?el('div',{class:'bosses'},t.bossCheck.map(b=>el('div',{class:'boss small'},C(t.chars.find(c=>c.carry)?.key)?.trust==='low'&&b.verdict!=='clears'?el('span',{class:'tag'},'Cannot judge'):el('span',{class:'tag '+({clears:'good',close:'mid'}[b.verdict]||'bad')},{clears:'Should clear',close:'Close','too slow':'Too slow'}[b.verdict]),el('strong',{},b.name),el('span',{},b.time>600?'over 10 minutes':`about ${Math.round(b.time)}s of ${b.limit}s`),b.proven?el('span',{class:'tag good'},'Proven line-up'):null,el('span',{class:'dim'},b.tip)))):null)}
const fail=m=>{const k=tab;results[k]={fail:m};show(k)};
async function run(kind,p,key){key=key||kind;results[key]=null;saveAll();
  try{jobId=(await api('/api/start',{kind,...p,limits:sendLimits(),settings:{...opts,resist:opts.resist/100}})).id}catch(e){results[key]={fail:e.message};return draw()}
  draw();$('#job').hidden=false;const id=jobId;
  while(jobId===id){let j;try{j=await api('/api/job?id='+id)}catch{j={done:true,error:'The app has stopped. Start it again and reload this page.'}}
    $('#job i').style.width=(j.progress||0)*100+'%';$('#job p').textContent=j.text||'';
    if(j.done){jobId=null;results[key]=j.error?{fail:j.error}:j.result;if(!j.error)keep('results',results);$('#job').hidden=true;draw();$('#out')?.scrollIntoView({block:'start'});break}
    await new Promise(r=>setTimeout(r,400))}}
$('#stop').onclick=()=>api('/api/stop',{});
api('/api/state').then(s=>{S=s;if(S.roster)fitRoster();draw()}).catch(e=>main.replaceChildren(el('p',{},e.message)));
