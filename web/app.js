'use strict';
let S=null, tab='home', jobId=null;
const $=s=>document.querySelector(s), main=$('#main');
const el=(t,a={},...k)=>{const e=document.createElement(t);for(const[x,v]of Object.entries(a)){if(v==null||v===false)continue;if(x==='class')e.className=v;else if(x.startsWith('on'))e.addEventListener(x.slice(2),v);else if(x==='value')e.value=v;else if(x==='checked')e.checked=v;else if(v===true)e.setAttribute(x,'');else e.setAttribute(x,v)}e.append(...k.flat().filter(c=>c!=null&&c!==false));return e};
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}}, keep=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{}};
const num=n=>Math.round(n).toLocaleString('en-US'), pct=n=>(n*100).toFixed(1)+'%';
const ST={hp:'HP',atk:'ATK',def:'DEF',hp_:'HP%',atk_:'ATK%',def_:'DEF%',eleMas:'EM',enerRech_:'ER',critRate_:'CRIT Rate',critDMG_:'CRIT DMG',heal_:'Healing',physical_dmg_:'Physical DMG'};
const stat=k=>ST[k]||k.replace('_dmg_','').replace(/^./,c=>c.toUpperCase())+' DMG';
const SLOT={flower:'Flower',plume:'Plume',sands:'Sands',goblet:'Goblet',circlet:'Circlet'};
const ORDER=Object.keys(SLOT);
let teams=load('teams',null), opts=Object.assign({ping:80,level:100,resist:10,targets:1,duration:100,shatter:true,quests:true,particles:true,fullEnergy:false,noSets:[],weapons:false,minLevel:80,sustain:true},load('opts',{}));
let sug=load('sug',{carry:null,must:[],exclude:[]}), three=Object.assign({mode:'sim',carries:[],exclude:[],goal:'bosses'},load('three',{})), results=load('results',{}), proven=null;
let bld=Object.assign({key:null,name:'Build',gear:'best',worn:true,members:[]},load('bld',{}));      // best build: who, and the team they play in
let lim=Object.assign({chars:{},never:[]},load('lim',{}));      // build limits: {character: {er, cr, sets, mains, weapon, locks}} and pieces nobody may use
let upg=Object.assign({members:[]},load('upg',{}));      // what to upgrade next: which team
let nrg=Object.assign({members:[]},load('nrg',{}));      // energy and rotation: which team
let gear=Object.assign({what:'team',members:[]},load('gear',{}));      // artifact advice: what to find out, and for which team
let pul=Object.assign({what:'char',char:null,weapon:'',cons:0,talent:9,refine:1,mode:'team',members:[]},load('pul',{}));      // before you pull
let pln=Object.assign({count:2,carries:[],exclude:[],goal:'even'},load('pln',{}));      // several teams at once
const saveAll=()=>{keep('bld',bld);keep('pln',pln);keep('pul',pul);keep('upg',upg);keep('gear',gear);keep('nrg',nrg);keep('lim',lim);keep('teams',teams);keep('opts',opts);keep('sug',sug);keep('three',three)};
const C=k=>S.roster.chars.find(c=>c.key===k),G=k=>C(k)||S.pulls.chars.find(c=>c.key===k);      // G also knows characters this account does not own
async function api(p,b){if(window.browserApi)return window.browserApi(p,b);const r=await fetch(p,b?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:{});const j=await r.json();if(!r.ok)throw Error(j.error||'Something went wrong');return j}

// ---- the fight: general damage unless the player says otherwise. Stygian Onslaught has its own tab and never shows up in the others.
const PLAIN={level:100,resist:10,targets:1,duration:100},KINDS={general:'General damage',own:'My own enemy'},ELES=['pyro','hydro','cryo','electro','anemo','geo','dendro','physical'];
function fitFight(o){if(!KINDS[o.fight])o.fight=Object.keys(PLAIN).some(k=>o[k]!==undefined&&o[k]!==PLAIN[k])?'own':'general';o.res=o.res&&typeof o.res==='object'?o.res:{};return o}
fitFight(opts);
function enemy(f){const x=f==='own'?opts:PLAIN;return{fight:f,level:x.level,resist:x.resist/100,targets:x.targets,duration:x.duration,res:f==='own'?Object.fromEntries(Object.entries(opts.res).map(([k,v])=>[k,v/100])):{}}}
function fightText(f){const x=f==='own'?opts:PLAIN,r=f==='own'?Object.entries(opts.res).map(([k,v])=>`${v}% ${k}`):[];return`${x.targets>1?x.targets+' enemies':'One enemy'} at level ${x.level} with ${x.resist}% resistance${r.length?` (${r.join(', ')})`:''}, for ${x.duration} seconds.`}
const numberBox=(name,o,k,min,max,extra={})=>field(name,el('input',{type:'number',min,max,value:o[k]??'',style:'width:110px',...extra,onchange:e=>{if(e.target.value===''&&extra.placeholder!=null)delete o[k];else o[k]=Math.round(Math.min(max,Math.max(min,+e.target.value||0)));e.target.value=o[k]??'';saveAll()}}));
function fightBar(){const f=opts.fight;return el('div',{class:'fight'},el('h3',{},'What are you fighting?'),el('div',{class:'chips'},Object.entries(KINDS).map(([k,n])=>el('button',{class:'chip','aria-pressed':String(f===k),onclick:()=>{opts.fight=k;draw()}},n))),
  f==='own'?el('div',{class:'form'},el('div',{class:'row'},numberBox('Enemy level',opts,'level',1,120),numberBox('Resistance (%)',opts,'resist',-100,300),numberBox('Number of enemies',opts,'targets',1,5),numberBox('Fight length (s)',opts,'duration',20,300)),
    el('details',{open:Object.keys(opts.res).length>0},el('summary',{},'Different resistance to some elements'),el('div',{class:'row'},ELES.map(e=>numberBox(e[0].toUpperCase()+e.slice(1),opts.res,e,-100,300,{placeholder:opts.resist,style:'width:84px'}))))):
  el('p',{class:'dim small'},fightText(f)))}

const TABS=[['build','Best build','Build'],['suggest','Best team','Team'],['plan','Plan teams','Plan'],['compare','Compare teams','Compare'],['upgrade','Upgrades','Upgrades'],['gear','Artifacts','Gear'],['energy','Energy','Energy'],['pull','Before you pull','Pull'],['three','Stygian Onslaught','Stygian']],
  MORE=[['limits','Build limits','Limits'],['setups','Saved setups','Setups'],['settings','Settings']];
const wide=matchMedia('(min-width:1560px)'),phone=matchMedia('(max-width:760px)');for(const m of[wide,phone])m.addEventListener('change',()=>draw());
function nav(){const b=([k,n,short])=>el('button',{role:'tab','aria-label':n,'aria-selected':String(tab===k||k==='three'&&tab==='proven'),onclick:()=>{tab=k;draw();scrollTo(0,0)}},phone.matches&&short||n),here=MORE.find(([k])=>k===tab);
  return[...TABS.map(b),...(wide.matches?[el('span',{class:'gap'}),...MORE.map(b)]:[el('details',{class:'more'},el('summary',{class:here?'on':''},here?phone.matches&&here[2]||here[1]:'More'),el('div',{},MORE.map(([k,n])=>b([k,n]))))])]}
let setups=load('setups',[]),incoming=null;
function draw(){
  $('#tabs').replaceChildren(...(S.roster?nav():[]));
  $('#rosterBtn').textContent=S.roster?`${S.roster.chars.length} characters`:'';$('#rosterBtn').title=S.roster?`${S.roster.artifacts} usable artifacts. Load a newer export here`:'';
  $('#rosterBtn').onclick=()=>{tab='roster';draw()};
  $('#home').onclick=()=>{tab='home';draw();scrollTo(0,0)};
  main.replaceChildren(...(incoming?[offer()]:[]));
  ({home:vHome,build:vBuild,upgrade:vUpgrade,gear:vGear,energy:vEnergy,pull:vPull,three:vThree,compare:vCompare,suggest:vSuggest,plan:vPlan,limits:vLimits,setups:vSetups,proven:vProven,settings:vSettings,roster:vRoster})[S.roster?tab:'roster']();
  saveAll();
}
const head=(t,p)=>main.append(el('h2',{},t),el('p',{class:'lead'},p));
const dot=e=>el('i',{class:'dot '+e,title:e});
const toggle=(name,key,o=opts)=>el('label',{class:'check'},el('input',{type:'checkbox',checked:o[key],onchange:e=>{o[key]=e.target.checked;saveAll()}}),name);
const field=(n,...k)=>el('label',{class:'field'},n,...k);

function vHome(){const go=(k,t,d)=>el('button',{class:'card task',onclick:()=>{tab=k;draw();scrollTo(0,0)}},el('h3',{},t),el('p',{class:'dim'},d));
  main.append(el('h2',{class:'ask'},'What do you want to do?'),el('div',{class:'tasks'},
    go('build','Best build','Find the best weapon and artifacts you own for one character.'),
    go('suggest','Best team','Find the strongest teams from everyone you have, or for one character.'),
    go('plan','Plan teams','Build up to four teams at once that share no characters or gear.'),
    go('compare','Compare teams','Put teams side by side, with your own choices for gear and rotation.'),
    go('upgrade','Upgrades','See which level, talent, weapon or constellation adds the most damage to a team.'),
    go('gear','Artifacts','Which pieces to level, which domain to farm, and which pieces you can use up.'),
    go('energy','Energy and rotation','How much Energy Recharge everyone needs, and the rotation second by second.'),
    go('pull','Before you pull','Try a character or weapon you don\u2019t own in your teams, with your artifacts.'),
    go('three','Stygian Onslaught','Plan three teams for this season\u2019s bosses, or see what others cleared with.')))}
// Stygian Onslaught has two screens
const stygianNav=()=>main.append(el('div',{class:'chips sub'},[['three','Three teams'],['proven','Proven clears']].map(([k,n])=>el('button',{class:'chip','aria-pressed':String(tab===k),onclick:()=>{tab=k;draw()}},n))));

function vRoster(){
  if(!S.roster)main.append(el('section',{class:'intro'},el('h2',{},'Get the most out of the characters you own'),el('p',{},'Load your account once. The tool simulates whole fights with your characters, then tells you the best weapon, artifacts and teammates you already have, and how to play them.')));
  head(S.roster?'Your roster':'Load your account',window.browserApi?'Everything is read from a Genshin Optimizer export. It stays in this browser and is never uploaded.':'Everything is read from a Genshin Optimizer export and stays on this computer.');
  const f=el('input',{type:'file',accept:'.json,application/json',hidden:true,onchange:e=>e.target.files[0]&&take(e.target.files[0])});
  const msg=el('p',{class:'dim',role:'status'});
  const take=async file=>{msg.textContent='Reading '+file.name;try{const good=JSON.parse(await file.text()),before=S.roster?.chars.map(c=>c.key),old=S.roster&&teams?packTeams(teams):null;S=await api('/api/import',good);if(old)teams=unpackTeams(old);proven=null;moved={};keep('moved',moved);fitRoster(before);tab='home';draw()}catch(e){msg.textContent=e instanceof SyntaxError?'That file is not a JSON export. Pick the file that Genshin Optimizer downloaded.':e.message}};
  main.append(el('div',{class:'card drop',ondragover:e=>{e.preventDefault();e.currentTarget.classList.add('over')},ondragleave:e=>e.currentTarget.classList.remove('over'),ondrop:e=>{e.preventDefault();e.currentTarget.classList.remove('over');e.dataTransfer.files[0]&&take(e.dataTransfer.files[0])}},
    el('h3',{},'Drop your Genshin Optimizer export here'),el('p',{class:'dim',style:'margin:6px 0 14px'},'or'),el('button',{class:'main',onclick:()=>f.click()},S.roster?'Choose a newer export':'Choose the file'),!S.roster&&window.browserApi?el('button',{style:'margin-left:8px',onclick:async()=>{msg.textContent='Loading the example';try{const r=await fetch('example.json');if(!r.ok)throw Error('The example could not be downloaded.');take(new File([await r.blob()],'the example'))}catch(e){msg.textContent=e.message}}},'Try a made-up account'):null,f,msg),
   el('div',{class:'card'},el('h3',{},'How to get the file'),el('ol',{},el('li',{},'Open ',el('a',{href:'https://frzyc.github.io/genshin-optimizer/',target:'_blank',rel:'noopener'},'Genshin Optimizer'),' in the browser that has your data.'),el('li',{},'Go to Settings.'),el('li',{},'Under Database, press Download on your active database.')),el('p',{class:'dim'},'Any scanner that saves the GOOD format works too. Export again whenever your gear changes.'+(window.browserApi?'':' Your previous roster is kept as data/roster.previous.json.'))));
  if(S.roster){const no=S.roster.chars.filter(c=>!c.sim).map(c=>c.name);main.append(el('div',{class:'card'},el('p',{},`${S.roster.chars.length} characters, ${S.roster.weapons} weapons, ${S.roster.artifacts} of ${S.roster.total} artifacts at level ${S.roster.artifactLevel} or higher.${S.roster.artifactLevel<16?' Lower levels are included because you have few at 16 or higher.':''}`),no.length?el('p',{class:'dim'},'No simulator model yet: '+no.join(', ')+'.'):null,window.browserApi?el('button',{style:'margin-top:10px',onclick:async()=>{await window.forgetRoster();location.reload()}},'Remove my roster from this browser'):null))}
}
const firstTeams=()=>{teams=[1,2].map(n=>({name:'Team '+n,gear:'best',members:[]}))};
// Until January 2027 the tabs filled in teams by themselves. Take out the ones nobody changed, once.
function dropOldDefaults(){if(load('blank',false))return;keep('blank',true);const r=S.roster,is=(a,b)=>a.length&&String([...a].sort())===String([...b].sort());
  if(teams)teams=teams.filter(t=>!(t.gear!=='equipped'&&t.name===C(t.members[0]?.key)?.name&&t.members.every((m,i)=>Object.keys(m).every(k=>k==='key'||k==='carry')&&!!m.carry===(i===0))));
  if(is(three.carries,r.picks))three.carries=[];if(is(pln.carries,r.order.slice(0,pln.count)))pln.carries=[];
  if(bld.key&&is(bld.members.map(m=>m.key),C(bld.key)?.usual||[])&&bld.members.every(m=>Object.keys(m).length<3))bld.members=[{key:bld.key,carry:true}]}
// A newer export of the same account keeps every choice. Another account starts fresh instead of asking for characters it does not have.
function fitRoster(before=[]){const own=k=>C(k)?.sim,r=S.roster;
  if(before.some(k=>!C(k))||!three.carries.every(own)){three.carries=[];three.exclude=[];Object.assign(sug,{carry:null,must:[],exclude:[]});teams=null;lim={chars:{},never:[]};opts.minLevel=r.minLevel;Object.assign(bld,{key:null,members:[]});upg.members=[];gear.members=[];nrg.members=[];Object.assign(pln,{carries:[],exclude:[]});Object.assign(pul,{char:null,weapon:'',members:[]});results={};keep('results',results)}
  dropOldDefaults();if(!teams?.length)firstTeams();
  if(r.chars.filter(c=>c.sim&&c.level>=opts.minLevel).length<16)opts.minLevel=Math.min(opts.minLevel,r.minLevel)}
const trustTag=c=>c?.trust==='low'?el('span',{class:'tag bad',title:c.trustNote},'Undervalued'):c?.trust==='rough'?el('span',{class:'tag mid',title:c.trustNote},'Rough'):c?.trust==='checked'?el('span',{class:'tag good',title:'Compared with many real fights'},'Checked'):c?.trust?el('span',{class:'tag',title:'Not compared with real fights yet'},'Not checked'):null;

// ---- rotations in words
const STEP={E:'skill',Eh:'hold skill',Q:'burst','Q!':'wait for burst, burst',C:'charged attack',A:'aimed shot',D:'dash',J:'jump',P:'plunge'};
function inWords(rot){if(!rot||rot.includes('`'))return null;
  const one=x=>{const m=x.match(/^([NW])(\d+)$/);return m?m[1]==='N'?m[2]==='1'?'1 normal':m[2]+' normals':`wait ${+(m[2]/60).toFixed(1)} s`:STEP[x]||x};
  const part=s=>{const x=s.replace(/^\s*!/,'').trim().split(/\s+/).filter(Boolean);for(let p=1;p<=x.length/2;p++)if(x.length%p===0&&x.every((v,i)=>v===x[i%p])){const w=x.slice(0,p).map(one);return `${x.length/p} \u00d7 ${p>1?`(${w.join(', ')})`:w[0]}`}return x.map(one).join(', ')};
  const s=rot.split('>>').map(y=>y.split('|').map(part).filter(Boolean).join(', ')).filter(Boolean).join(', then supports, then ');return s?s[0].toUpperCase()+s.slice(1):null}
const coded=n=>/(^|\s)(E|Eh|Q|C|N\d+)(\s|$)/.test(n);
const styleText=n=>coded(n)?inWords(n.replace('then supports, then','>>'))||n:n;
const howTo=c=>c.rotation.includes('`')?c.rotationName||'Your own script':c.carry&&c.rotationName&&!coded(c.rotationName)?c.rotationName:inWords(c.rotation.split('>>').pop())||c.rotation;

// ---- character picker
let pickCb=null,pickFilter=null,pickEle='';
let pickFrom=null;
function pick(cb,filter,from=null){pickFrom=from;pickCb=cb;pickFilter=filter;pickEle='';$('#q').value='';drawPick();$('#picker').showModal();$('#q').focus()}
function drawPick(){const q=$('#q').value.toLowerCase();
  $('#eles').replaceChildren(el('div',{class:'chips'},['','pyro','hydro','cryo','electro','anemo','geo','dendro'].map(e=>el('button',{class:'chip','aria-pressed':String(pickEle===e),onclick:()=>{pickEle=e;drawPick()}},e?dot(e):null,e||'All'))));
  $('#grid').replaceChildren(...(pickFrom||S.roster.chars).filter(c=>c.sim&&(!pickFilter||pickFilter(c))&&(!pickEle||c.ele===pickEle)&&c.name.toLowerCase().includes(q)).map(c=>el('button',{onclick:()=>{$('#picker').close();pickCb(c.key)}},el('span',{class:'name'},dot(c.ele),el('span',{},c.name)),el('small',{},c.level?`Level ${c.level}, C${c.cons}`:`${c.rarity} stars`))))}
$('#q').oninput=drawPick;$('#closePick').onclick=()=>$('#picker').close();
$('#q').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();$('#grid button')?.click()}};

// ---- compare
function slot(t,i,me){const m=t.members[i];
  if(!m)return el('div',{class:'slot empty'},el('button',{onclick:()=>pick(k=>{const c=C(k);t.members.push({key:k,carry:c.carry&&!t.members.some(x=>x.carry)});draw()},c=>!t.members.some(x=>x.key===c.key))},'Add character'));
  const c=C(m.key);if(!c)return el('div',{class:'slot'},el('span',{},m.key+' is not in this roster'),el('button',{onclick:()=>{t.members.splice(i,1);draw()}},'Remove'));
  const rot=m.carry?(c.rotCarry||c.rotSupport):(c.rotSupport||c.rotCarry);
  return el('div',{class:'slot'},el('div',{class:'row between',style:'flex-wrap:nowrap'},el('div',{class:'name'},dot(c.ele),el('span',{title:c.name},c.name)),m.key===me?null:el('button',{class:'quiet small',style:'padding:2px 6px','aria-label':'Remove '+c.name,onclick:()=>{t.members.splice(i,1);draw()}},'Remove')),
    el('label',{class:'check small'},el('input',{type:'radio',name:'f'+teams.indexOf(t),checked:m.carry,onchange:()=>{t.members.forEach(x=>{x.carry=x===m;delete x.rotation});draw()}}),'Stays on the field'),
    el('details',{open:!!(m.sets||m.weapon!=null||m.rotation||m.asif)},el('summary',{},'Weapon, set, rotation, what if'),el('div',{style:'display:grid;gap:8px'},
      field('Weapon',el('select',{onchange:e=>{e.target.value===''?delete m.weapon:m.weapon=+e.target.value;saveAll()}},el('option',{value:''},m.key===me?'Best one I own':'Equipped one'),c.weapons.map(w=>el('option',{value:w.id,selected:m.weapon===w.id},w.label)))),
      field('Artifact set',el('select',{onchange:e=>{e.target.value?m.sets=[e.target.value]:delete m.sets;saveAll()}},el('option',{value:''},'Best usual set'),Object.entries(S.sets).sort((a,b)=>a[1].localeCompare(b[1])).map(([k,n])=>el('option',{value:k,selected:m.sets?.[0]===k},n)))),
      field('Rotation',el('input',{type:'text',value:m.rotation||'',placeholder:(rot?.includes('`')?c.styles[m.carry?'field':'off'][0]:rot)||'E | Q',onchange:e=>{const v=e.target.value.trim();v?m.rotation=v:delete m.rotation;saveAll()}})),whatIf(m,c))))}
function vCompare(){
  head('Compare teams','Build any teams you like. All buffs, reactions and energy are simulated.');
  teams.forEach((t,n)=>main.append(el('section',{class:'card'},el('div',{class:'row between'},el('input',{type:'search',value:t.name,'aria-label':'Team name',style:'font-weight:600',onchange:e=>{t.name=e.target.value||'Team';saveAll()}}),
    el('div',{class:'row'},el('select',{'aria-label':'Artifacts',onchange:e=>{t.gear=e.target.value;saveAll()}},el('option',{value:'best',selected:t.gear!=='equipped'},'Find the best artifacts'),el('option',{value:'equipped',selected:t.gear==='equipped'},'Use equipped artifacts')),
      el('button',{class:'quiet',onclick:()=>{teams.splice(n+1,0,{...structuredClone(t),name:t.name+' copy'});draw()}},'Duplicate'),el('button',{class:'quiet',onclick:()=>{teams.splice(n,1);draw()}},'Delete'))),
    el('div',{class:'slots'},[0,1,2,3].map(i=>slot(t,i))))));
  main.append(el('section',{class:'card'},fightBar()));
  opts.share??=true;const note=limitNote(Object.keys(lim.chars));if(note)main.append(note);
  main.append(el('div',{class:'row'},el('button',{onclick:()=>{teams.push({name:'Team '+(teams.length+1),gear:'best',members:[]});draw()}},'Add team'),
    el('button',{class:'main',disabled:!!jobId,onclick:()=>{const ts=teams.filter(t=>t.members.length);ts.length?run('compare',{teams:ts,share:opts.share,weapons:opts.weapons}):fail('Add at least one character first.')}},'Compare'),
    toggle('Teams may use the same artifacts','share'),toggle('Also try my other weapons','weapons')),el('div',{id:'out',style:'margin-top:24px'}));
  show('compare')}

// ---- best build
function chooseBuild(k){bld.key=k;bld.members=[{key:k,carry:true}];draw()}
function vBuild(){
  head('Best build','Pick a character and the team they play in. You get the weapon and artifacts that give the whole team the most damage.');
  const c=bld.key&&C(bld.key);if(bld.key&&!c)Object.assign(bld,{key:null,members:[]});
  const few=c&&bld.members.length<4,used=c?.usual?.every(x=>C(x)?.sim)&&bld.members.length<2?c.usual:null;
  main.append(el('section',{class:'card form'},el('div',{class:'row'},el('h3',{},'Who are you building?'),el('button',{class:'chip',onclick:()=>pick(chooseBuild)},c?dot(c.ele):null,c?c.name:'Choose a character')),
    c?el('div',{},el('h3',{},'In which team?'),el('p',{class:'dim small'},c.usual&&String(bld.members.map(m=>m.key))===String(c.usual)?'Real players have used these four together. Change anyone you like.':'The best build depends on the team, so use the one you really play.'),
      el('div',{class:'slots'},[0,1,2,3].map(i=>slot(bld,i,bld.key))),few?el('div',{class:'row',style:'margin-top:10px'},el('span',{class:'small'},el('strong',{},'This team has '+(bld.members.length===1?'only one character':bld.members.length+' characters')+'. '),'With fewer than four, the result can be far from what you would see in a real team.'),
        used?el('button',{class:'small',onclick:()=>{bld.members=used.map((x,i)=>({key:x,carry:i===0}));draw()}},'Use a team real players have used: '+used.map(x=>C(x).name).join(', ')):null,
        c.carry?el('button',{class:'small',onclick:()=>{sug.carry=c.key;sug.must=[];tab='suggest';draw();scrollTo(0,0)}},'Find teammates first'):null):null):null,
    c?el('label',{class:'check'},el('input',{type:'checkbox',checked:bld.worn,onchange:e=>{bld.worn=e.target.checked;saveAll()}}),'Teammates keep what they wear now'):null,
    c?fightBar():null,c?limitNote(bld.members.map(m=>m.key)):null,
    el('div',{},el('button',{class:'main big',disabled:!!jobId||!c,onclick:()=>run('build',{key:bld.key,members:bld.members,worn:bld.worn})},'Find the best build'))),el('div',{id:'out'}));
  show('build')}
function showBuild(o,r){const t=r.teams[0],c=t.chars.find(x=>x.key===r.key),up=r.now?t.dps/r.now.dps-1:null,rank=(title,note,rows)=>rows.length>1?el('section',{class:'card'},el('h3',{},title),el('p',{class:'dim small',style:'margin-bottom:8px'},note),rows.slice(0,8).map(x=>el('div',{class:'rank'},el('span',{},x.best?el('strong',{},x.name):x.name,x.more?el('span',{class:'dim small',style:'display:block'},x.more):null),el('div',{class:'track'},el('i',{style:`width:${x.dps/t.dps*100}%;background:${x.best?'var(--go)':'var(--dim)'}`})),el('span',{class:'num'},x.best?'Best':`${((x.dps/t.dps-1)*100).toFixed(1).replace('-','\u2212').replace('\u22120.0','0.0')}%`)))):null;
  o.append(...[el('section',{class:'card summary'},el('h2',{},up==null?`Best build for ${c.name}`:up<.01?`${c.name} is already well built`:`${c.name}: ${(up*100).toFixed(up<.1?1:0)}% more team damage`),
      el('p',{class:'dim'},(r.now?`The team does ${num(r.now.dps)} DPS with what ${c.name} wears now, and ${num(t.dps)} with this build. `:`The team does ${num(t.dps)} DPS. There is no comparison with today, because ${c.name} does not wear a full set now. `)+(r.fight||'')),
      el('div',{class:'pieces'},el('div',{},el('span',{class:'dim small'},'Weapon'),el('strong',{},c.weapon?`${c.weapon.name} R${c.weapon.refine}`:'None'),c.weapon?el('span',{class:'small now'},C(c.key)?.weapon===c.weapon.id?'Already on':(x=>x?'Now on '+x.name:'In your bag')(S.roster.chars.find(x=>x.weapon===c.weapon.id))):null),[...c.artifacts].sort((a,b)=>ORDER.indexOf(a.slot)-ORDER.indexOf(b.slot)).map(a=>el('div',{},el('span',{class:'dim small'},SLOT[a.slot]),el('strong',{},stat(a.main)),el('span',{class:'small'},a.setName),el('span',{class:'dim small'},a.subs.map(([k,v])=>`${stat(k)} ${v}`).join(', ')),el('span',{class:'small now'},a.location===c.key?'Already on':a.location?'Now on '+(C(a.location)?.name||a.location):'In your bag')))),
      el('p',{class:'dim small'},`CRIT ${pct(c.stats.critRate_)} / ${pct(c.stats.critDMG_)}, ER ${pct(c.stats.enerRech_)}, EM ${num(c.stats.eleMas||0)}. ${num(r.sims)} setups simulated in ${r.seconds} seconds.`),
      r.rebuilt?.length?el('p',{class:'small'},`${r.rebuilt.join(' and ')} ${r.rebuilt.length>1?'do':'does'} not wear a full set, so spare pieces were chosen for them.`):null),
    rank('Other weapons you own','Change in team damage, each with its own best artifacts. Gaps under about 3% are too small to matter.',r.weapons.map(w=>({...w,name:`${w.name} R${w.refine}`,more:[w.level<90?`level ${w.level}`:'',w.owner?'on '+w.owner:''].filter(Boolean).join(', ')}))),
    rank('Other sets','With the best weapon. These are not fine-tuned piece by piece, so they can do slightly better than shown.',r.sets),card(t,'build')].filter(Boolean))}

// ---- artifact advice
const gearName=a=>`${S.sets[a.set]||a.setName} ${SLOT[a.slot].toLowerCase()}`;
const gearText=a=>`${stat(a.main)}, level ${a.level}${a.subs.length?': '+a.subs.map(([k,v])=>stat(k)+' '+v).join(', '):''}`;
function vGear(){
  head('Artifacts','Find out which pieces to level, which domain to farm, and which pieces you can use up.');
  gear.members=gear.members.filter(m=>C(m.key));const none=!gear.members.length,team=gear.what==='team';
  main.append(el('section',{class:'card form'},
    el('div',{},el('h3',{style:'margin-bottom:8px'},'What do you want to know?'),el('div',{class:'chips'},[['team','What to level and farm'],['clean','What I can use up']].map(([k,n])=>el('button',{class:'chip','aria-pressed':String(gear.what===k),onclick:()=>{gear.what=k;draw()}},n)))),
    team?needTeam(gear):null,team?fightBar():el('p',{class:'dim'},'Compares every 5-star piece with what each of your characters needs, in any team.'),limitNote(team?gear.members.map(m=>m.key):[]),
    el('div',{class:'row'},team?el('button',{class:'main big',disabled:!!jobId||none,onclick:()=>run('advice',{members:gear.members})},'Get advice'):el('button',{class:'main big',disabled:!!jobId,onclick:()=>run('clean',{})},'Check my pieces'),
      el('span',{class:'dim small'},team?'Takes one to three minutes. Keep this tab in front.':'Takes a few seconds.'))),el('div',{id:'out'}));
  show(team?'advice':'clean')}
function showAdvice(o,r){const t=r.teams[0],up=x=>x<.0095?'under 1%':'+'+(x*100).toFixed(x<.1?1:0)+'%',l=r.level,d=r.domains,half=x=>x.sets.map(s=>s.name).join(' and ');
  const level=l.length?(top=>l.map(x=>el('div',{class:'rank wide'},el('span',{},el('strong',{},gearName(x.piece)),` for ${x.name}`,el('span',{class:'dim small',style:'display:block'},gearText(x.piece)),
      el('span',{class:'dim small',style:'display:block'},`Replaces: ${x.worn?gearName(x.worn)+', '+gearText(x.worn):'nothing'}`)),
    el('div',{class:'track'},el('i',{style:`width:${x.expect/top*100}%;background:var(--go)`})),el('span',{class:'num'},'+'+(x.expect*100).toFixed(1)+'%',el('span',{class:'dim small',style:'display:block'},x.chance>.985?'almost certain':`${Math.round(x.chance*100)}% chance`)))))(Math.max(...l.map(x=>x.expect))):null;
  const farm=d.length?(top=>d.map(x=>el('div',{class:'rank wide'},el('span',{},el('strong',{},x.name),el('span',{class:'dim small',style:'display:block'},half(x)),el('span',{class:'dim small',style:'display:block'},`Helps ${x.who.map(w=>w.name).join(', ')||t.chars.find(c=>c.carry).name}${x.sets.some(s=>s.used)?'':', mostly with loose pieces'}`)),
    el('div',{class:'track'},el('i',{style:`width:${x.month/top*100}%;background:var(--go)`})),el('span',{class:'num'},up(x.month),el('span',{class:'dim small',style:'display:block'},`first week: ${up(x.week)}`)))))(Math.max(...d.map(x=>x.month))):null;
  const close=d.length>1&&d[1].month>d[0].month*.8;
  o.append(...[el('section',{class:'card summary'},el('h2',{},l.length?l[0].expect<.01&&!(d[0]?.month>=.03)?'Only small gains left from artifacts':`Level your ${gearName(l[0].piece)} first`:d.length?`Farm ${d[0].name}`:'Little left to gain from artifacts for this team'),
      el('p',{class:'dim'},`Your team does ${num(t.dps)} DPS with the best pieces you have at level. ${r.fight||''}`),
      l.length?null:el('p',{},r.unlevelled?`None of your ${num(r.unlevelled)} lower-level pieces has a real chance to beat what this team can already wear.`:'You have no lower-level pieces to try.'),
      d.length&&d[0].month>=.03?null:el('p',{},'A month of farming adds very little here, so talents, weapons and levels are likely the better use of your resin. '),
      d.length&&d[0].month>=.03?null:el('div',{style:'margin:10px 0'},el('button',{onclick:()=>{upg.members=gear.members.map(m=>({...m}));tab='upgrade';draw();scrollTo(0,0)}},'See upgrades for this team')),
      el('p',{class:'dim small'},`${num(r.sims)} setups simulated in ${r.seconds} seconds.`)),
    level?el('section',{class:'card'},el('h3',{},'Pieces to level'),el('p',{class:'dim small',style:'margin-bottom:8px'},'The bar is the average gain in team damage, counting the times it turns out badly. The chance is how often the piece ends up better than the one it replaces. Gains for the same slot do not add up.'),level):null,
    farm?el('section',{class:'card'},el('h3',{},'Where to farm'),el('p',{class:'dim small',style:'margin-bottom:8px'},`Average gain in team damage after four weeks of spending all your resin there (${r.runs} runs a week)${l.length?', on top of the pieces above':''}. It assumes you level every promising piece. Luck varies a lot.`),farm,close?el('p',{class:'small'},`${d[0].name} and ${d[1].name} are too close to call. Pick the one whose sets your other characters can use too.`):null):null,
    el('details',{class:'card'},el('summary',{},'Which substats are worth the most'),el('p',{class:'dim small',style:'margin:8px 0'},'How much one average roll adds to the whole team\u2019s damage, with the gear each of them has now.'),
      el('div',{class:'slots'},r.stats.map(c=>el('div',{},el('div',{class:'name'},dot(c.ele),el('span',{},c.name)),c.worth.length?el('ul',{class:'small'},c.worth.slice(0,5).map(w=>el('li',{},`${stat(w.stat)}: +${(w.gain*100).toFixed(1)}%`))):el('p',{class:'dim small'},'No substat changes the team\u2019s damage noticeably.'))))),
    el('p',{class:'dim small'},'Drop chances come from community data. Gains are simulated, and nobody has checked them in the game.'),
    lowTrust(t)?el('section',{class:'card'},el('p',{class:'small'},C(t.chars.find(c=>c.carry).key).trustNote,' Their own pieces may be worth more than shown.')):null,card(t,'advice')].filter(Boolean))}
function showClean(o,r){const g=r.go,low=g.filter(a=>a.level<20),full=g.length-low.length,locked=g.filter(a=>a.lock).length;let all=false,sl='',set='';
  const box=el('div',{}),sets=[...new Set(g.map(a=>a.set))].sort((a,b)=>(S.sets[a]||a).localeCompare(S.sets[b]||b));
  const list=()=>{const x=g.filter(a=>(!sl||a.slot===sl)&&(!set||a.set===set)),n=all?x.length:40;box.replaceChildren(el('p',{class:'dim small',style:'margin:10px 0'},`${num(x.length)} pieces`),...x.slice(0,n).map(a=>el('div',{class:'row between',style:'padding:6px 0;border-top:1px solid var(--line)'},el('span',{},el('strong',{},gearName(a)),el('span',{class:'dim small',style:'display:block'},gearText(a))),a.lock?el('span',{class:'tag'},'Locked in game'):null)),x.length>n?el('button',{style:'margin-top:10px',onclick:()=>{all=true;list()}},`Show all ${num(x.length)}`):'')};
  o.append(el('section',{class:'card summary'},el('h2',{},g.length?`You can use up ${num(g.length)} of ${num(r.total)} five-star pieces`:'Keep all your five-star pieces'),
      el('p',{},g.length?'Nobody you own needs these. They all have better pieces, or better ones waiting to be levelled, even if levelling one of these went very well.':'Every piece could still be useful to somebody you own.'),
      full||locked?el('p',{class:'dim'},[full?`${num(full)} of them ${full>1?'are':'is'} already level 20.`:'',locked?`${num(locked)} ${locked>1?'are':'is'} locked in the game, so look at ${locked>1?'those':'it'} again before you unlock ${locked>1?'them':'it'}.`:''].filter(Boolean).join(' ')):null,
      el('p',{class:'dim small'},`This is an estimate from stats, not a simulation, and it only knows the characters you own. Keep a piece if you plan to pull someone who wants it. Pieces somebody wears are never listed.${r.other?` ${num(r.other)} pieces from sets the simulator cannot judge yet are left out.`:''}`)),
    g.length?el('section',{class:'card'},el('h3',{},'Pieces you can use up'),el('div',{class:'row',style:'margin-top:10px'},
      el('select',{'aria-label':'Slot',onchange:e=>{sl=e.target.value;list()}},el('option',{value:''},'Every slot'),ORDER.map(s=>el('option',{value:s},SLOT[s]))),
      el('select',{'aria-label':'Set',onchange:e=>{set=e.target.value;list()}},el('option',{value:''},'Every set'),sets.map(s=>el('option',{value:s},S.sets[s]||s)))),box):'');
  if(g.length)list()}
// ---- energy and rotation
function vEnergy(){
  head('Energy and rotation','See how much Energy Recharge everyone in a team needs, and what the rotation looks like second by second. It uses the gear they wear now.');
  nrg.members=nrg.members.filter(m=>C(m.key));
  main.append(el('section',{class:'card form'},needTeam(nrg),fightBar(),limitNote(nrg.members.map(m=>m.key)),
    el('div',{class:'row'},el('button',{class:'main big',disabled:!!jobId||!nrg.members.length,onclick:()=>run('energy',{members:nrg.members})},'Check energy'),el('span',{class:'dim small'},'Takes about a minute. Keep this tab in front.'))),el('div',{id:'out'}));
  show('energy')}
const PRESS={skill:'skill',burst:'burst',attack:'normal attack',charge:'charged attack',dash:'dash',jump:'jump',aim:'aimed shot',walk:'walk',low_plunge:'plunge',high_plunge:'plunge'};
// Turns on the field: who, from when to when, and what they press
function turns(r){const out=[];let t=null;
  for(const[at,c,a]of r.acts){if(!t){t={c,from:at,to:at,acts:[]};const p=out.at(-1);if(p&&at-p.to>1)t.wait=at-p.to-.3}if(a==='swap'){t.to=at;out.push(t);t=null}else{t.acts.push([at,a]);t.to=at}}
  if(t){t.to=r.length;out.push(t)}return out}
function pressed(t){const out=[];for(const[,a]of t.acts){const n=PRESS[a]||a.replaceAll('_',' '),l=out.at(-1);if(l&&l[0]===n)l[1]++;else out.push([n,1])}
  const s=out.map(([n,k])=>k>1?`${k} ${n}s`.replace('dashs','dashes').replace('walks','walk'):n).join(', ');return s?s[0].toUpperCase()+s.slice(1):'Nothing'}
function timeline(r,ts){const W=18,who=r.order.map(k=>r.energy.find(x=>x.key===k));
  return el('div',{class:'lanes'},el('div',{class:'who'},who.map(x=>el('div',{},dot(x.ele),x.name)),el('div',{})),el('div',{class:'roll',tabindex:0,role:'group','aria-label':'Timeline. The same is listed under Every turn in words.'},el('div',{style:`width:${r.length*W}px`},
    who.map((x,i)=>el('div',{class:'lane'},ts.filter(t=>t.c===i).map(t=>el('i',{class:'on',style:`left:${t.from*W}px;width:${Math.max(4,(t.to-t.from)*W-2)}px`,title:`${x.name}, ${t.from.toFixed(1)} to ${t.to.toFixed(1)} s: ${pressed(t).toLowerCase()}`})),
      r.acts.filter(a=>a[1]===i&&(a[2]==='skill'||a[2]==='burst')).map(a=>el('b',{class:a[2],style:`left:${a[0]*W}px`,title:`${x.name}, ${a[0].toFixed(1)} s: ${a[2]}`},a[2]==='skill'?'E':'Q')))),
    el('div',{class:'axis'},Array.from({length:Math.floor(r.length/5)+1},(_,i)=>el('span',{class:'small dim',style:`left:${i*5*W}px`},i*5+' s'))))))}
const whole=x=>Math.round(x*100)+'%';
// Team damage at each amount of Energy Recharge, 100% is today
function erChart(c){const W=300,H=110,L=34,B=18,lo=Math.min(.9,Math.floor(Math.min(...c.curve.map(p=>p.dps))*10)/10),hi=Math.max(1.05,...c.curve.map(p=>p.dps)),e=c.curve.map(p=>p.er),x=v=>L+(v-e[0])/(e.at(-1)-e[0])*(W-L-18),y=v=>6+(hi-v)/(hi-lo)*(H-B-8);
  const s=(n,a,...k)=>{const q=document.createElementNS('http://www.w3.org/2000/svg',n);for(const[i,v]of Object.entries(a))q.setAttribute(i,v);q.append(...k);return q},tip=(q,t)=>{const z=s('title',{});z.textContent=t;q.append(z);return q},txt=(a,t)=>s('text',{...a,fill:'var(--dim)','font-size':11},t);
  const g=s('svg',{viewBox:`0 0 ${W} ${H}`,role:'img','aria-label':`Team damage by Energy Recharge for ${c.name}`,class:'er'},...[lo,1].map(v=>s('line',{x1:L,x2:W-8,y1:y(v),y2:y(v),stroke:'var(--line)'})),...[lo,1].map(v=>txt({x:L-5,y:y(v)+4,'text-anchor':'end'},Math.round(v*100)+'%')),
    s('line',{x1:x(c.now),x2:x(c.now),y1:4,y2:H-B,stroke:'var(--dim)','stroke-width':1.5,'stroke-dasharray':'6 4'}),s('polyline',{points:c.curve.map(p=>x(p.er)+','+y(p.dps)).join(' '),fill:'none',stroke:'var(--go)','stroke-width':2,'stroke-linejoin':'round','stroke-linecap':'round'}),
    ...c.curve.map(p=>tip(s('rect',{x:x(p.er)-7,y:0,width:14,height:H-B,fill:'transparent'}),`${whole(p.er)} Energy Recharge: ${Math.round(p.dps*100)}% of today\u2019s team damage, ${p.bursts.toFixed(1)} bursts a fight`)),...e.filter((v,i)=>i%5===0).map(v=>txt({x:x(v),y:H-4,'text-anchor':'middle'},whole(v))));return g}
function erWords(c){const times=b=>b.toFixed(1).replace('.0','')+(b===1?' burst':' bursts');
  if(!c.uses)return['','No burst','This rotation never uses their burst, so Energy Recharge does nothing for them unless their own kit turns it into damage.'];
  if(c.verdict==='more')return['bad',`Aim for ${whole(c.want)}`,`That gives ${times(c.wantBursts)} a fight instead of ${times(c.bursts)}, and about ${Math.round(c.gain*100)}% more team damage even after giving up ${Math.round(c.rolls)} rolls of ${stat(c.best)}.`];
  if(c.verdict==='less')return['mid','More than needed',`${whole(c.want)} is enough. Turning the rest into ${stat(c.best)}, about ${Math.round(c.rolls)} substat rolls, would add about ${Math.round(c.gain*100)}% team damage.`];
  return['good','Enough',c.now<=1.005?'They need no extra Energy Recharge. Going higher costs more in other stats than it adds.':c.low<=1.005?'Team damage stays the same even without extra Energy Recharge.':c.now-c.low<.06?'Do not go lower. Less costs bursts and damage.':`Anything from ${whole(c.low)} keeps the damage.`]}
function showEnergy(o,r){const t=r.teams[0],ts=turns(r),main=t.chars.find(c=>c.carry),more=r.energy.filter(c=>c.verdict==='more'),less=r.energy.filter(c=>c.verdict==='less'),names=l=>l.map(c=>c.name).join(l.length>2?', ':' and '),waits=ts.reduce((a,x)=>a+(x.wait||0),0),all=r.energy.filter(c=>c.uses);
  o.append(...[el('section',{class:'card summary'},el('h2',{},more.length?`${names(more)} need${more.length>1?'':'s'} more Energy Recharge`:less.length?`${names(less)} ${less.length>1?'have':'has'} more Energy Recharge than needed`:all.length?'Everyone has enough Energy Recharge':'Nobody uses a burst in this rotation'),
      el('p',{class:'dim'},`Your team does ${num(t.dps)} DPS now. Everyone starts ${r.full?'with full':'without'} energy. ${r.fight||''}`),
      r.rebuilt.length?el('p',{class:'small'},`${r.rebuilt.join(' and ')} ${r.rebuilt.length>1?'do':'does'} not wear a full set, so spare pieces were chosen for them.`):null,
      el('div',{class:'ers'},r.energy.map(c=>{const[k,w,why]=erWords(c);return el('div',{},el('div',{class:'row between'},el('span',{class:'name'},dot(c.ele),c.name),el('span',{class:'tag '+k},w)),
        el('p',{},el('strong',{class:'num'},whole(c.now)),el('span',{class:'dim'},' Energy Recharge now')),el('p',{class:'small'},why),
        c.uses?el('p',{class:'small dim'},c.bursts<.05?'Never gets their burst ready in this fight.':`${c.bursts.toFixed(1).replace('.0','')} burst${c.bursts===1?'':'s'} a fight, the first after ${Math.round(c.first)} s. Costs ${c.cost} energy.`):null,
        c.curve?.length?el('details',{},el('summary',{},'Damage at other amounts'),el('p',{class:'dim small'},'Team damage against today. The dashed line is what they have now.'),erChart(c),el('table',{class:'small'},el('tr',{},['ER','Damage','Bursts'].map(h=>el('th',{},h))),c.curve.map(p=>el('tr',{},el('td',{},whole(p.er)),el('td',{},Math.round(p.dps*100)+'%'),el('td',{},p.bursts.toFixed(1)))))):null,
        c.sources.length?el('details',{},el('summary',{},'Where the energy comes from'),el('p',{class:'dim small'},'Energy in one fight, before their own Energy Recharge.'),el('ul',{},c.sources.slice(0,8).map(x=>el('li',{class:'row between'},el('span',{},x.name),el('span',{class:'num'},Math.round(x.amount)))))):null)})),
      el('p',{class:'dim small'},`The rotation stays the same in every test, so small ups and downs are timing and not worth chasing. ${num(r.sims)} setups simulated in ${r.seconds} seconds.`)),
    el('section',{class:'card'},el('h3',{},'The rotation, second by second'),el('p',{class:'dim small'},`One simulated fight with average damage. A bar means they are on the field, E is the skill and Q is the burst. Scroll sideways for the whole fight.`),timeline(r,ts),
      waits>=2?el('p',{class:'small'},el('strong',{},`About ${Math.round(waits)} seconds go to waiting `),`for a skill or burst to be ready. Extra attacks from ${main?.name||'the on-field character'} fit there.`):null,
      el('details',{},el('summary',{},'Every turn in words'),el('ol',{class:'turns'},ts.map(x=>el('li',{},el('span',{class:'num dim'},x.from.toFixed(1)+' s'),el('strong',{},r.energy.find(y=>y.key===r.order[x.c]).name),el('span',{},pressed(x),x.wait?el('span',{class:'dim'},` (after waiting ${x.wait.toFixed(1)} s)`):null)))))),
    card(t,'energy')].filter(Boolean))}

// ---- upgrades
const toUpgrade=t=>{upg.members=t.chars.map(c=>({key:c.key,carry:c.carry}));results.upgrade=null;tab='upgrade';draw();scrollTo(0,0)};
function vUpgrade(){
  head('Upgrades','Pick a team you play. Every possible upgrade is simulated with the gear they wear now, so you can see which one adds the most damage.');
  upg.members=upg.members.filter(m=>C(m.key));const none=!upg.members.length;
  main.append(el('section',{class:'card form'},needTeam(upg),
    fightBar(),limitNote(upg.members.map(m=>m.key)),
    el('div',{class:'row'},el('button',{class:'main big',disabled:!!jobId||none,onclick:()=>run('upgrade',{members:upg.members})},'Find the best upgrades'),el('span',{class:'dim small'},'Takes about a minute.'))),el('div',{id:'out'}));
  show('upgrade')}
const chipTeams=o=>[...S.roster.chars].filter(c=>c.usual?.[0]===c.key&&c.usual.every(k=>C(k)?.level>=70)).sort((a,b)=>(S.roster.picks.includes(b.key)-S.roster.picks.includes(a.key))||({checked:2,rough:1}[b.trust]||0)-({checked:2,rough:1}[a.trust]||0)).slice(0,6).map(c=>el('button',{class:'chip','aria-pressed':String(String(o.members.map(m=>m.key))===String(c.usual)),title:c.usual.map(k=>C(k).name).join(', '),onclick:()=>{o.members=c.usual.map((k,i)=>({key:k,carry:i===0}));draw()}},dot(c.ele),c.name));
const needTeam=(o,mine=chipTeams(o))=>el('div',{},el('h3',{},'Which team?'),mine.length?el('div',{class:'chips',style:'margin:8px 0 12px'},mine):null,
  el('div',{class:'slots'},[0,1,2,3].map(i=>slot(o,i))),o.members.length&&o.members.length<4?el('p',{class:'small',style:'margin-top:10px'},'With fewer than four characters, the result can be far from what you would see in a real team.'):null);

// ---- before you pull
function vPull(){
  head('Before you pull','Try a character or weapon you don\u2019t own. It joins one of your teams with artifacts from your own bag, and both versions are simulated.');
  pul.members=pul.members.filter(m=>C(m.key));
  const P=S.pulls,one=pul.what==='char',c=one?P.chars.find(x=>x.key===pul.char):null;if(!c)pul.char=null;
  const arms=P.weapons.filter(w=>!one||w.type===c?.type);if(!arms.some(w=>w.key===pul.weapon))pul.weapon='';if(!c?.carry)pul.mode='team';
  const set=(k,v)=>()=>{pul[k]=v;draw()},chip=(k,v,t)=>el('button',{class:'chip','aria-pressed':String(pul[k]===v),onclick:set(k,v)},t),kinds=[...new Set(arms.map(w=>w.type))].sort();
  const arm=field(one?'Their weapon':'Weapon',el('select',{onchange:e=>{pul.weapon=e.target.value;draw()}},el('option',{value:''},one?'Best one I already own':'Choose a weapon'),kinds.map(k=>el('optgroup',{label:k[0].toUpperCase()+k.slice(1)},arms.filter(w=>w.type===k).map(w=>el('option',{value:w.key,selected:pul.weapon===w.key},`${w.name} (${w.rarity} stars)`))))));
  const ready=(one?c:pul.weapon)&&(pul.mode==='new'||pul.members.length);
  main.append(el('section',{class:'card form'},el('div',{},el('h3',{},'What are you thinking of getting?'),el('div',{class:'chips',style:'margin-top:8px'},chip('what','char','A character'),chip('what','weapon','A weapon'))),
    el('div',{class:'row',style:'align-items:end'},one?field('Character',el('button',{class:'chip',onclick:()=>pick(k=>{pul.char=k;pul.weapon='';draw()},null,P.chars)},c?dot(c.ele):null,c?c.name:'Choose')):null,!one||c?arm:null,
      one&&c?numberBox('Constellation',pul,'cons',0,6):null,one&&c?numberBox('Talent levels',pul,'talent',1,10):null,pul.weapon?numberBox('Refinement',pul,'refine',1,5):null),
    c?carryNotes([c.key]):null,
    one&&c?.carry?el('div',{},el('h3',{},'Where should they play?'),el('div',{class:'chips',style:'margin-top:8px'},chip('mode','team','In one of my teams'),chip('mode','new','In a new team built around them'))):null,
    pul.mode==='team'||!one?needTeam(pul):null,fightBar(),pul.mode==='team'||!one?limitNote(pul.members.map(m=>m.key)):null,
    el('div',{class:'row'},el('button',{class:'main big',disabled:!!jobId||!ready,onclick:()=>{const{what,...p}=pul;run('pull',{...p,char:one?pul.char:null,mode:one?pul.mode:'team',minLevel:opts.minLevel})}},'Try it'),el('span',{class:'dim small'},`Takes about ${pul.mode==='new'&&one?'two to four':'one to two'} minutes. Keep this tab in front.`))),el('div',{id:'out'}));
  show('pull')}
function showPull(o,r){const now=r.now,cards=(now?[...r.teams,now]:r.teams),SAME=.03,best=r.teams[0],pc=x=>`${x>0?'+':'\u2212'}${Math.abs(x*100).toFixed(0)}%`;
  const word=x=>x>=SAME?`${pc(x)} damage`:x>-SAME?'About the same damage':`${pc(x)} damage`,top=Math.max(...cards.map(t=>t.dps));
  o.append(el('section',{class:'card summary'},el('h2',{},now?`${best.name}: ${best.gain>=SAME?pc(best.gain)+' damage':best.gain>-SAME?'about the same damage as now':'less damage than now'}`:'The best teams around them'),
    el('p',{class:'dim'},`${now?`Your team does ${num(now.dps)} DPS now with your best artifacts${r.now.name.includes('weapons')?' and weapons':''}. `:''}${r.fight||''}`),
    el('div',{style:'margin-top:10px'},cards.map(t=>el('div',{class:'rank'},el('span',{},t.name,t===now||!now?null:el('span',{class:'dim small',style:'display:block'},word(t.gain)+(t.unsafe?'. Loses your only healer or shield':''))),el('div',{class:'track'},el('i',{style:`width:${t.dps/top*100}%;background:${t===now?'var(--dim)':'var(--go)'}`})),el('span',{class:'num'},num(t.dps))))),
    el('p',{class:'dim small'},`New characters and weapons count as level 90. Gaps under 3% are too small to tell apart. This only measures damage, not comfort, healing or exploring. ${num(r.sims)} setups simulated in ${r.seconds} seconds.`)),
    ...[now&&best.gain<SAME&&pul.char&&best.chars.some(c=>c.carry&&c.key===pul.char)?el('section',{class:'card'},el('p',{},`This team was built for ${now.chars.find(c=>c.carry).name}, so it may not suit ${best.chars.find(c=>c.carry).name}.`),el('button',{style:'margin-top:10px',onclick:()=>{pul.mode='new';results.pull=null;draw();scrollTo(0,0)}},'Try a new team built around them')):null].filter(Boolean),
    ...cards.map(t=>card(t,'pull')))}
const TALENT={auto:'normal attacks',skill:'skill',burst:'burst'};
function upName(x,to=x.to){const n=x.name;return x.kind==='level'?`${n} to level ${to}`:x.kind==='weapon'?`${x.what} on ${n} to level ${to}`:x.kind==='refine'?`${x.what} on ${n} to R${to}`:x.kind==='cons'?`${n} to C${to}`:x.kind==='artifacts'?`${n}: level ${x.what} artifact${x.what>1?'s':''} to the maximum`:`${n}\u2019s ${TALENT[x.kind]} to ${to}`}
function upCost(x){const m=n=>n>=1e6?(n/1e6).toFixed(1)+' million':num(n);
  if(TALENT[x.kind])return[`Now ${x.now}. ${m(x.mora)} Mora`,x.weekly?`${x.weekly} weekly boss drop${x.weekly>1?'s':''}`:'',x.crown?'1 Crown of Insight':'','talent books'].filter(Boolean).join(', ');
  if(x.kind==='level')return`Now ${x.now}. `+(x.now===80&&x.to===90?'171 Hero\u2019s Wit and 685,000 Mora':'EXP books and Mora')+([20,40,50,60,70,80].includes(x.now)?', plus ascension materials if not done yet':'');
  return x.kind==='weapon'?`Now ${x.now}. Enhancement ore and Mora`:x.kind==='artifacts'?'With average luck on the substats':x.kind==='refine'?`Now R${x.now}. Another copy`:`Now C${x.now}. Another copy`}
function showUpgrade(o,r){const t=r.teams[0],SMALL=.005,gain=x=>'+'+(x*100).toFixed(1)+'%',seen=x=>x.gain>=SMALL||(x.topGain||0)>=SMALL,farm=r.items.filter(x=>x.group==='farm'&&seen(x)),copies=r.items.filter(x=>x.group==='copies'&&seen(x)),none=r.items.filter(x=>!seen(x)),best=farm.find(x=>x.gain>=SMALL),swap=r.swap>=.01?r.swap:0;
  const list=(title,note,xs)=>xs.length?el('section',{class:'card'},el('h3',{},title),el('p',{class:'dim small',style:'margin-bottom:8px'},note),(top=>xs.map(x=>el('div',{class:'rank'},el('span',{},upName(x),el('span',{class:'dim small',style:'display:block'},upCost(x)+(x.top&&x.topGain>=SMALL&&x.topGain>x.gain?`. All the way to ${x.top}: ${gain(x.topGain)}`:''))),el('div',{class:'track'},el('i',{style:`width:${Math.max(0,x.gain)/top*100}%;background:var(--go)`})),el('span',{class:'num'},x.gain>=SMALL?gain(x.gain):'under 0.5%'))))(Math.max(SMALL,...xs.map(x=>x.gain)))):null;
  o.append(...[el('section',{class:'card summary'},el('h2',{},best?`Next: ${upName(best)}, ${gain(best.gain)}`:'Nothing left to level up that adds damage'),
      el('p',{class:'dim'},`Your team does ${num(t.dps)} DPS now. ${r.fight||''}`),
      swap?el('div',{class:'row between',style:'margin-top:12px'},el('p',{},el('strong',{},`Free first: ${gain(swap)} from artifacts you already own. `),'It may take pieces from characters outside this team.'),el('button',{onclick:()=>{teams.push({name:'Best artifacts',gear:'best',members:t.chars.map(c=>({key:c.key,carry:c.carry,weapon:c.weapon?.id}))});tab='compare';draw();scrollTo(0,0)}},'Add to compare')):null,
      r.rebuilt.length?el('p',{class:'small'},`${r.rebuilt.join(' and ')} ${r.rebuilt.length>1?'do':'does'} not wear a full set, so spare pieces were chosen for them.`):null,
      el('p',{class:'dim small'},`${num(r.sims)} setups simulated in ${r.seconds} seconds.`)),
    list('Levels, talents and weapons','What you can farm for. The bars show how much damage the whole team gains from that one step.',farm),
    list('Constellations and refinements','These need another copy, so they are kept apart. Effects that only heal, shield or make a character easier to play count as nothing here.',copies),
    none.length?el('details',{class:'card'},el('summary',{},`Not worth it for damage (${none.length})`),el('p',{class:'dim small',style:'margin:8px 0'},'Each adds less than 0.5%, too little to tell apart from chance.'),el('ul',{},none.map(x=>el('li',{},upName(x))))):null,
    lowTrust(t)?el('section',{class:'card'},el('p',{class:'small'},C(t.chars.find(c=>c.carry).key).trustNote,' Their own upgrades may be worth more than shown.')):null,card(t,'upgrade')].filter(Boolean))}

// ---- suggest
const chips=(list,o,k)=>el('div',{class:'chips'},list.map(x=>el('button',{class:'chip','aria-label':'Remove '+C(x)?.name,onclick:()=>{o[k]=o[k].filter(y=>y!==x);draw()}},dot(C(x)?.ele),C(x)?.name||x,' ×')),el('button',{class:'chip',onclick:()=>pick(c=>{o[k]=[...new Set([...o[k],c])];draw()},c=>!o[k].includes(c.key)&&(k!=='carries'||c.carry))},'Add'));
function limits(){return el('div',{class:'row'},el('label',{class:'check'},'Lowest level to use',el('input',{type:'number',min:1,max:90,value:opts.minLevel,style:'width:76px',onchange:e=>{opts.minLevel=+e.target.value;saveAll()}})),toggle('Needs a healer or shield','sustain'),toggle('Also try my other weapons','weapons'))}
function vSuggest(){
  head('Best team','Find the strongest teams from everyone you have. Many line-ups are simulated, then the best ones get their artifacts optimised.');
  const c=sug.carry&&C(sug.carry);
  main.append(el('section',{class:'card',style:'display:grid;gap:14px'},el('div',{class:'row'},el('strong',{},'On-field character'),el('button',{class:'chip',onclick:()=>pick(k=>{sug.carry=k;sug.must=sug.must.filter(x=>x!==k);draw()},x=>x.carry)},c?dot(c.ele):null,c?c.name:'Anyone'),c?el('button',{class:'quiet small',onclick:()=>{sug.carry=null;draw()}},'Clear'):el('span',{class:'dim small'},'Leave it on Anyone and the best ones are found for you.')),c?carryNotes([c.key]):null,
    el('div',{class:'row'},el('strong',{},'Must include'),chips(sug.must,sug,'must')),el('div',{class:'row'},el('strong',{},'Leave out'),chips(sug.exclude,sug,'exclude')),limits(),fightBar(),limitNote(Object.keys(lim.chars)),
    el('div',{},el('button',{class:'main',disabled:!!jobId,onclick:()=>sug.must.length>3?fail('Pick at most three characters to include.'):run('suggest',{...sug,minLevel:opts.minLevel,sustain:opts.sustain,weapons:opts.weapons})},'Find teams'),el('span',{class:'dim small',style:'margin-left:12px'},(c?'Takes about four minutes.':'Takes five minutes or more when anyone can be on the field.')+' Keep this tab in front.'))),el('div',{id:'out'}));
  show('suggest')}

// ---- several teams
const GOALS={even:['All teams strong','Nobody gives up a lot so that another team gains a little.'],weakest:['The weakest team as strong as possible','For content where every team has to hold its own.'],total:['The most damage added up','One team may end up much weaker.']};
function vPlan(){
  const n=pln.count;pln.carries=pln.carries.filter(C);pln.exclude=pln.exclude.filter(k=>C(k)&&!pln.carries.includes(k));
  head('Plan teams','Up to four teams that can be used side by side. No character, weapon or artifact is used twice.');
  const got=pln.carries.length,short=!got?'Leave this empty and the best ones are found for you.':got<n?`The other ${n-got===1?'one is':n-got+' are'} found for you.`:got>6?'Pick at most six.':got>n?`The best ${n} of these ${got} are chosen for you.`:'';
  main.append(el('section',{class:'card form'},el('div',{},el('h3',{},'How many teams?'),el('div',{class:'chips',style:'margin-top:8px'},[1,2,3,4].map(k=>el('button',{class:'chip','aria-pressed':String(n===k),onclick:()=>{pln.count=k;draw()}},k===1?'1 team':k+' teams')))),
    el('div',{},el('h3',{},'Who stays on the field?'),el('p',{class:'dim small',style:'margin-bottom:8px'},'You can choose the main damage dealers yourself. Supports are always found for you. ',short?el('strong',{},short):null),chips(pln.carries,pln,'carries'),carryNotes(pln.carries)),
    n>1?el('div',{},el('h3',{},'What matters most?'),el('div',{class:'chips',style:'margin:8px 0'},Object.entries(GOALS).map(([k,[t]])=>el('button',{class:'chip','aria-pressed':String(pln.goal===k),onclick:()=>{pln.goal=k;draw()}},t))),el('p',{class:'dim small'},GOALS[pln.goal][1])):null,
    el('div',{class:'row'},el('strong',{},'Leave out'),chips(pln.exclude,pln,'exclude')),limits(),fightBar(),limitNote(Object.keys(lim.chars)),
    el('div',{class:'row'},el('button',{class:'main big',disabled:!!jobId||got>6,onclick:()=>run('several',{...pln,minLevel:opts.minLevel,sustain:opts.sustain,weapons:opts.weapons},'plan')},n===1?'Build the team':`Build ${n} teams`),el('span',{class:'dim small'},(got<n?'Takes about five minutes for two teams, longer for more. Choosing who stays on the field is faster.':'Takes a few minutes, longer with more teams.')+' Keep this tab in front.'))),el('div',{id:'out'}));
  show('plan')}

// ---- what if, playstyle
const WHAT=[['level','Level',100],['cons','Constellation',6],['auto','Normal attack',10],['skill','Skill',10],['burst','Burst',10]];
function whatIf(o,c){return el('div',{class:'small'},el('div',{class:'dim'},'What if they had'),el('div',{class:'row',style:'gap:8px;align-items:end'},WHAT.map(([k,n,max])=>{const now=k==='level'||k==='cons'?c[k]:c.talent[k],min=k==='cons'?0:1;
  return field(n,el('input',{type:'number',min,max,placeholder:now,value:o.asif?.[k]??'','aria-label':`${c.name}: what if ${n}`,style:'width:64px',onchange:e=>{const a={...o.asif};if(e.target.value===''||+e.target.value===now)delete a[k];else a[k]=Math.round(Math.min(max,Math.max(min,+e.target.value||0)));e.target.value=a[k]??'';Object.keys(a).length?o.asif=a:delete o.asif;saveAll()}}))})))}
const whatText=(o,c)=>WHAT.filter(([k])=>o?.asif?.[k]!=null).map(([k,n])=>`${n.toLowerCase()} ${o.asif[k]}`).join(', ');
const styleName=(c,w,r)=>r?.startsWith('#')?styleText(c.styles[w][+r.slice(1)]||'unknown'):r;
function playstyle(x,c,w,title){const ways=c.styles[w],now=x.play?.[w],own=now!=null&&!now.startsWith('#');
  const set=v=>{x.play={...x.play};v==null?delete x.play[w]:x.play[w]=v;if(!Object.keys(x.play).length)delete x.play;draw()};
  return el('div',{class:'row'},el('strong',{},title),el('select',{'aria-label':`${c.name}: ${title}`,style:'max-width:100%',onchange:e=>set(e.target.value===''?null:e.target.value==='own'?c[w==='field'?'rotCarry':'rotSupport']?.replace(/`[^`]*`/g,'').trim()||'E | Q':e.target.value)},
      el('option',{value:''},'Automatic'),ways.map((n,i)=>el('option',{value:'#'+i,selected:now==='#'+i},styleText(n))),el('option',{value:'own',selected:own},'My own rotation')),
    own?el('input',{type:'text',value:now,'aria-label':`${c.name}: own rotation ${title}`,onchange:e=>set(e.target.value.trim()||null)}):null)}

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
function limitText(k){const x=lim.chars[k];if(!x)return'';return[x.er?`ER at least ${x.er}%`:'',x.cr?`CRIT Rate at least ${x.cr}%`:'',x.sets?.length?x.sets.map(s=>S.sets[s]||s).join(' or '):'',...Object.entries(x.mains||{}).filter(([,m])=>m.length).map(([s,m])=>`${SLOT[s]}: ${m.map(stat).join(' or ')}`),x.weapon?'weapon locked':'',C(k)?.sim&&x.play?.field?`on field: ${styleName(C(k),'field',x.play.field)}`:'',C(k)?.sim&&x.play?.off?`off field: ${styleName(C(k),'off',x.play.off)}`:'',x.asif?`what if: ${whatText(x)}`:'',x.locks?.length?`${x.locks.length} artifact${x.locks.length>1?'s':''} locked`:''].filter(Boolean).join('; ')}
function sendLimits(){const chars={};for(const[k,x]of Object.entries(lim.chars)){const c=C(k);if(!c?.sim||!limitText(k))continue;
    const locks=(x.locks||[]).map(p=>{const a=findPiece(p);if(!a)throw Error(`${c.name}\u2019s locked ${p.slot} is not in this roster any more. Remove it under Build limits.`);return a.id});
    const w=x.weapon?findWeapon(c,x.weapon):null;if(x.weapon&&!w)throw Error(`The weapon locked to ${c.name} is not in this roster any more. Choose another under Build limits.`);
    chars[k]={er:x.er,cr:x.cr,sets:x.sets,mains:x.mains,locks,weapon:w?.id,play:x.play,asif:x.asif}}
  return{chars,never:lim.never.map(findPiece).filter(Boolean).map(a=>a.id)}}
function vLimits(){
  head('Build limits','Rules for how a character is built and played, everywhere in the tool. They are never quietly ignored: if one cannot be met, you are told which.');
  for(const k of Object.keys(lim.chars)){const c=C(k);if(!c)continue;const x=lim.chars[k];
    const n=(name,key,max,ph)=>field(name,el('input',{type:'number',min:0,max,value:x[key]||'',placeholder:ph,'aria-label':`${c.name}: ${name}`,style:'width:120px',onchange:e=>{const v=Math.min(max,Math.max(0,+e.target.value||0));v?x[key]=v:delete x[key];e.target.value=v||'';saveAll()}}));
    main.append(el('section',{class:'card',style:'display:grid;gap:14px'},el('div',{class:'row between'},el('h3',{class:'name'},dot(c.ele),el('span',{},c.name)),el('button',{class:'quiet',onclick:()=>{delete lim.chars[k];draw()}},'Remove limits')),
      el('div',{class:'row'},n('Energy Recharge at least (%)','er',400,'No minimum'),n('CRIT Rate at least (%)','cr',100,'No minimum'),
        field('Weapon',el('select',{'aria-label':c.name+': weapon',onchange:e=>{if(e.target.value){for(const o of Object.keys(lim.chars))if(o!==k&&C(o)&&lim.chars[o].weapon&&String(findWeapon(C(o),lim.chars[o].weapon)?.id)===e.target.value)delete lim.chars[o].weapon;x.weapon=c.weapons.find(w=>String(w.id)===e.target.value).label}else delete x.weapon;draw()}},el('option',{value:''},'Not locked'),c.weapons.map(w=>el('option',{value:w.id,selected:!!x.weapon&&findWeapon(c,x.weapon)?.id===w.id},w.label))))),
      el('div',{class:'row'},el('strong',{},'Allowed 4-piece sets'),el('div',{class:'chips'},(x.sets||[]).map(s=>el('button',{class:'chip','aria-label':'Remove '+S.sets[s],onclick:()=>{x.sets=x.sets.filter(y=>y!==s);draw()}},S.sets[s]||s,' \u00d7')),
        el('select',{'aria-label':c.name+': add an allowed set',onchange:e=>{x.sets=[...new Set([...(x.sets||[]),e.target.value])];draw()}},el('option',{value:''},x.sets?.length?'Add another':'Any'),Object.entries(S.sets).sort((a,b)=>a[1].localeCompare(b[1])).map(([s,m])=>el('option',{value:s},m))))),
      Object.entries(MAINS).map(([s,ms])=>el('div',{class:'row'},el('strong',{},SLOT[s]),el('div',{class:'chips'},ms.map(m=>{const on=x.mains?.[s]?.includes(m);return el('button',{class:'chip','aria-pressed':String(!!on),onclick:()=>{x.mains??={};x.mains[s]=on?x.mains[s].filter(y=>y!==m):[...(x.mains[s]||[]),m];draw()}},stat(m))})),x.mains?.[s]?.length?null:el('span',{class:'dim small'},'Usual main stats'))),
      playstyle(x,c,'field','When on the field'),playstyle(x,c,'off','When supporting'),whatIf(x,c),
      el('details',{open:!!x.locks?.length},el('summary',{},'Locked artifacts'),el('div',{style:'display:grid;gap:8px;margin-top:8px'},ORDER.map(s=>{const cur=(x.locks||[]).find(p=>p.slot===s),at=cur&&findPiece(cur);
        return field(SLOT[s],el('select',{'aria-label':`${c.name}: locked ${s}`,style:'max-width:100%',onchange:e=>{x.locks=(x.locks||[]).filter(p=>p.slot!==s);const a=S.roster.pieces.find(a=>String(a.id)===e.target.value);if(a)lock(k,a);draw()}},cur&&!at?el('option',{value:'gone',selected:true},'Not in this roster any more'):null,el('option',{value:'',selected:!cur},'Not locked'),
          S.roster.pieces.filter(a=>a.slot===s).sort((a,b)=>(b.location===k)-(a.location===k)||(S.sets[a.set]||a.set).localeCompare(S.sets[b.set]||b.set)||b.level-a.level).map(a=>el('option',{value:a.id,selected:at?.id===a.id},(a.location===k?'Equipped: ':'')+pieceText(a)))))})))))}
  main.append(el('div',{class:'row'},el('button',{class:Object.keys(lim.chars).some(C)?'':'main',onclick:()=>pick(k=>{L(k);draw()},c=>!lim.chars[c.key])},'Add a character')));
  const gone=lim.never.filter(findPiece);
  main.append(el('section',{class:'card',style:'margin-top:16px'},el('h3',{},'Artifacts nobody may use'),gone.length?null:el('p',{class:'dim'},'None. Open \u201cArtifacts and damage\u201d on a result to add pieces here or to lock them to a character.'),
    gone.map(x=>{const a=findPiece(x);return el('div',{class:'row between',style:'padding:6px 0'},el('span',{class:'small'},`${SLOT[a.slot]}: ${pieceText(a)}`),el('button',{class:'quiet small',onclick:()=>{lim.never=lim.never.filter(y=>y!==x);draw()}},'Allow again'))})),
   el('p',{class:'dim small'},'Energy Recharge and CRIT Rate are the values shown on a result. Bonuses that only work in combat are not counted. \u201cUse equipped artifacts\u201d ignores the artifact and weapon rules. \u201cAutomatic\u201d tries the built-in playstyles and keeps the best. What-if levels also count for the three teams; results that use them are marked. A weapon or set chosen for one team under Compare teams goes before the ones here.'))}
const limitNote=ks=>{const on=ks.filter(k=>C(k)&&limitText(k));return on.length||lim.never.some(findPiece)?el('p',{class:'small'},el('strong',{},'Build limits are on: '),on.map(k=>`${C(k).name} (${limitText(k)})`).concat(lim.never.filter(findPiece).length?[`${lim.never.filter(findPiece).length} artifact(s) never used`]:[]).join('. ')+'. ',el('button',{class:'quiet small',onclick:()=>{tab='limits';draw()}},'Change')):null};
function pieceButtons(c,a){const p=S.roster.pieces.find(x=>x.id===a.id&&x.set===a.set&&x.slot===a.slot&&x.main===a.main);if(!p)return null;const mine=lockedTo(p)===c.key,no=isNever(p),redo=e=>{saveAll();e.target.closest('.row').replaceWith(pieceButtons(c,a))};
  return el('span',{class:'row',style:'gap:6px;margin-top:4px'},el('button',{class:'quiet small','aria-pressed':String(mine),onclick:e=>{mine?unlock(p):lock(c.key,p);redo(e)}},mine?'Unlock':'Lock to '+c.name),el('button',{class:'quiet small','aria-pressed':String(no),onclick:e=>{if(no)lim.never=lim.never.filter(x=>!same(x,p));else{unlock(p);lim.never.push(snap(p))}redo(e)}},no?'Allow again':'Never use'))}

// ---- three teams
function carryNotes(ks){const by={};for(const c of ks.map(G))if(c&&c.trust!=='checked')(by[c.trustNote||'Nobody has compared these numbers with real boss clears yet.']??=[]).push(c);
  return Object.keys(by).length?el('div',{class:'small notes'},Object.entries(by).map(([n,cs])=>el('p',{},trustTag(cs[0]),' ',el('strong',{},cs.map(c=>c.name).join(', ')),' ',el('span',{class:'dim'},n)))):null}
function vThree(){stygianNav();const sim=three.mode==='sim',done=results.three&&!results.three.fail,names=l=>l.map(k=>C(k)?.name||k).join(', ');
  head('Three teams','One team per Dire boss of this season. No character and no artifact is used twice.');
  const mode=(v,t,d)=>el('label',{class:'choice'+(three.mode===v?' on':'')},el('input',{type:'radio',name:'mode',checked:three.mode===v,onchange:()=>{three.mode=v;draw()}}),el('span',{},el('strong',{},t),el('span',{class:'dim small'},d)));
  const goals={bosses:'Clearing this season\u2019s bosses',weakest:'The strongest weakest team',total:'The highest total DPS'};
  const extra=[three.exclude.length?'leaving out '+names(three.exclude):'',sim&&three.goal!=='bosses'?goals[three.goal].toLowerCase():'',sim?`level ${opts.minLevel} and up`:'',sim&&!opts.sustain?'no healer or shield needed':'',opts.weapons?'trying other weapons':''].filter(Boolean).join(', ');
  const go=el('button',{class:'main big',disabled:!!jobId,onclick:()=>run('split',{...three,minLevel:opts.minLevel,sustain:opts.sustain,weapons:opts.weapons},'three')},done?'Build them again':'Build three teams');
  const form=el('div',{class:'form'},el('div',{class:'choices'},mode('sim','Best plan from my whole roster','Makes the hardest fight as comfortable as possible.'),mode('proven','Only teams others have cleared with','Fits your artifacts to line-ups recorded this season.')),
    sim?el('div',{},el('h3',{},'Who stays on the field?'),el('p',{class:'dim small',style:'margin-bottom:8px'},three.carries.length<3?'Leave this empty and the best ones are found for you, or choose the main damage dealers yourself.':'One main damage dealer per team. The supports are found for you.'),el('div',{class:'row'},chips(three.carries,three,'carries')),carryNotes(three.carries)):null,
    el('details',{class:'extra',open:three.open,ontoggle:e=>{three.open=e.target.open;keep('three',three)}},el('summary',{},'More options',extra?el('span',{class:'dim'},': '+extra):null),el('div',{class:'form'},
      el('div',{class:'row'},el('strong',{},'Leave out'),chips(three.exclude,three,'exclude')),
      sim?el('div',{class:'row'},el('strong',{},'Aim for'),el('select',{'aria-label':'Aim for',onchange:e=>{three.goal=e.target.value;saveAll()}},Object.entries(goals).map(([v,n])=>el('option',{value:v,selected:three.goal===v},n)))):null,
      sim?limits():toggle('Also try my other weapons','weapons'))),
    limitNote(Object.keys(lim.chars)),el('div',{class:'row'},go,el('span',{class:'dim small'},'Takes a few minutes, longer on a slower computer. Keep this tab in front.')));
  main.append(done?el('details',{class:'card edit'},el('summary',{},el('strong',{},'Change the plan'),el('span',{class:'dim'},sim?three.carries.length?' On the field: '+names(three.carries):' On-field characters found for you':' Only teams others have cleared with')),form):el('section',{class:'card'},form),el('div',{id:'out'}),
    el('details',{class:'card'},el('summary',{},'How far to trust the boss times'),el('ul',{},el('li',{},'They are rough. For Tsaritsa and Sandrone they were compared with many real clears.'),el('li',{},'Do not use them for characters marked Undervalued.'),el('li',{},'Boss fights always begin with no energy, whatever you chose under Settings.'),el('li',{},'Boss numbers can be edited in data/bosses.json.'))));
  show('three')}

// ---- proven clears
async function vProven(){stygianNav();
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
  head('Settings','These apply to every simulation. You choose the enemy where you build and compare teams.');
  if(window.browserApi)main.append(el('section',{class:'card'},el('p',{},'You are using the browser version. It gives the same results as the Windows version in the repository, but each simulation is about 7 times slower. Keep this tab in front while it works.')));
  const n=(name,k,min,max,help,step=1)=>field(name,el('input',{type:'number',min,max,step,value:opts[k],style:'max-width:140px',onchange:e=>{opts[k]=Math.min(max,Math.max(min,+e.target.value||0));e.target.value=opts[k];saveAll()}}),el('span',{class:'dim small',style:'color:var(--dim)'},help));
  main.append(el('section',{class:'card',style:'display:grid;gap:16px'},n('Ping (ms)','ping',0,500,'Added after every swap, skill and burst. High ping favours teams with fewer swaps.'),
    toggle('Count the CRIT Rate from Shattering Ice (two Cryo characters, only while the enemy is affected by Cryo)','shatter'),toggle('Character quest upgrades are unlocked (for example Yae Miko, Qiqi and Cyno)','quests'),
    toggle('Enemies drop a little energy (one particle every 8 to 12 seconds)','particles'),toggle('Fights begin with full energy','fullEnergy'),
    el('div',{class:'row'},el('span',{},'Do not count the 4-piece effect of'),el('div',{class:'chips'},opts.noSets.map(s=>el('button',{class:'chip','aria-label':'Count '+S.sets[s]+' again',onclick:()=>{opts.noSets=opts.noSets.filter(y=>y!==s);draw()}},S.sets[s]||s,' \u00d7')),el('select',{'aria-label':'Set whose 4-piece effect should not count',onchange:e=>{opts.noSets=[...new Set([...opts.noSets,e.target.value])];draw()}},el('option',{value:''},'Choose a set'),Object.entries(S.sets).sort((a,b)=>a[1].localeCompare(b[1])).map(([s,m])=>el('option',{value:s},m))))),
    el('p',{class:'dim small'},'Other conditions, such as stacks and reactions, are played out in the simulation instead of being assumed, so they have no switch.')),
   el('section',{class:'card'},el('h3',{},'Rotation shorthand'),el('p',{class:'dim',style:'margin:6px 0'},'Used in the rotation box when you compare teams.'),el('p',{},el('code',{},'E'),' skill, ',el('code',{},'Eh'),' hold skill, ',el('code',{},'Q'),' burst if ready, ',el('code',{},'N3'),' three normals, ',el('code',{},'C'),' charged, ',el('code',{},'A'),' aimed, ',el('code',{},'D'),' dash, ',el('code',{},'J'),' jump, ',el('code',{},'P'),' plunge, ',el('code',{},'W30'),' wait 30 frames.'),
     el('p',{},'Put ',el('code',{},'|'),' between parts. A part starting with E or Q is skipped while it is on cooldown. Start a part with ',el('code',{},'!'),' to always play it. Example: ',el('code',{},'E | Q | ! N3 C N3 C'))),
   el('section',{class:'card'},el('h3',{},'How far to trust the numbers'),el('ul',{},el('li',{},'DPS comes from gcsim, which plays the fight hundreds of times. Use it to compare teams rather than as the exact number you will see.'),el('li',{},'Every result is the average of three fights with quicker and slower timing, so builds that need perfect timing do not win.'),el('li',{},'Artifacts are chosen for team DPS. Off-field characters are tried with both damage and support builds. Shields and healing do not count towards DPS, so near-ties can be decided by those.'),el('li',{},'Tsaritsa, Danica, Silverdawn, Torrents of Spring and Epochal Advent are not in gcsim yet. I added them from game data with estimated animation timing. Teams with them are marked as estimates.'),el('li',{},'Checked against recorded runs on mhydps.cn with equal gear, strong players land about 1.3 to 1.5 times above the simulator. Mavuika, Mualani, Varka, Varesa, Mizuki, Zibai, Arlecchino and Wriothesley are undervalued: their teams are stronger than shown.'))))}

// ---- saved setups
// A setup holds teams, build limits, settings and the three-team choices. Weapons are kept by name, because their numbers change with every export.
const packTeams=ts=>ts.map(t=>({...t,members:t.members.map(({weapon,...m})=>{const w=weapon!=null&&C(m.key)?.weapons.find(w=>w.id===weapon);return w?{...m,weaponName:w.label}:m})}));
const unpackTeams=ts=>ts.map(t=>({...t,members:t.members.map(({weaponName,...m})=>{const c=C(m.key),w=weaponName&&c&&findWeapon(c,weaponName);return w?{...m,weapon:w.id}:m})}));
const setupNow=name=>structuredClone({v:1,name,teams:packTeams(teams),lim,opts,three,sug});
const FIGHT=['fight','res','level','resist','targets','duration','shatter','particles','fullEnergy','noSets'];
// Only what makes sense on another account: no locked gear, no what-if levels, no account settings.
function forOthers(x){const o={v:1,name:x.name,teams:x.teams.map(t=>({name:t.name,gear:'best',members:t.members.map(({key,carry,sets,rotation})=>({key,carry,sets,rotation}))})),lim:{chars:{},never:[]},opts:Object.fromEntries(FIGHT.map(k=>[k,x.opts[k]])),three:{mode:x.three.mode,carries:x.three.carries,exclude:[],goal:x.three.goal}};
  for(const[k,{er,cr,sets,mains,play}]of Object.entries(x.lim.chars))if(er||cr||sets?.length||play||Object.values(mains||{}).some(m=>m.length))o.lim.chars[k]={er,cr,sets,mains,play};return o}
// Setups from links and files are checked field by field. Nothing in them is trusted.
function cleanSetup(x,mine=false){let dropped=0;if(!x||x.v!==1||!Array.isArray(x.teams))throw Error('This is not a setup from this tool.');
  const str=(v,n=60)=>typeof v==='string'?v.slice(0,n):undefined,key=v=>typeof v==='string'&&/^[A-Za-z]{2,40}$/.test(v),n=(v,a,b)=>Number.isFinite(v)?Math.min(b,Math.max(a,v)):undefined,arr=(v,m=20)=>Array.isArray(v)?v.slice(0,m):[],obj=v=>v&&typeof v==='object'&&!Array.isArray(v)?v:{};
  const rot=v=>{if(typeof v!=='string')return;if(mine?v.length<4000:v.length<400&&/^[A-Za-z0-9 |!>#]+$/.test(v))return v;dropped++},set=v=>arr(v,8).filter(s=>S.sets[s]),tidy=o=>Object.fromEntries(Object.entries(o).filter(([,v])=>v!==undefined&&!(Array.isArray(v)&&!v.length)&&!(v&&typeof v==='object'&&!Array.isArray(v)&&!Object.keys(v).length)));
  const asif=v=>tidy(Object.fromEntries(WHAT.map(([k,,m])=>[k,n(obj(v)[k],k==='cons'?0:1,m)]))),piece=p=>key(p?.set)&&SLOT[p.slot]&&str(p.main)?{set:p.set,slot:p.slot,main:p.main,level:n(p.level,0,20)??0,rarity:n(p.rarity,1,5)??5,subs:arr(p.subs,5).filter(s=>Array.isArray(s)&&typeof s[0]==='string'&&Number.isFinite(s[1])).map(s=>[s[0],s[1]])}:null;
  const chars={};for(const[k,v]of Object.entries(obj(x.lim?.chars)).slice(0,150))if(key(k))chars[k]=tidy({er:n(v?.er,0,400),cr:n(v?.cr,0,100),sets:set(v?.sets),mains:tidy(Object.fromEntries(Object.keys(MAINS).map(s=>[s,arr(v?.mains?.[s]).filter(m=>MAINS[s].includes(m))]))),weapon:str(v?.weapon,100),locks:arr(v?.locks,5).map(piece).filter(Boolean),play:tidy({field:rot(v?.play?.field),off:rot(v?.play?.off)}),asif:asif(v?.asif)});
  const o=obj(x.opts),b=k=>typeof o[k]==='boolean'?o[k]:undefined,t=obj(x.three),g=obj(x.sug);
  const out={v:1,name:str(x.name)||'Setup',teams:x.teams.slice(0,30).map(t=>({name:str(t?.name)||'Team',gear:t?.gear==='equipped'?'equipped':'best',members:arr(t?.members,4).filter(m=>key(m?.key)).filter((m,i,a)=>a.findIndex(y=>y.key===m.key)===i).map(m=>tidy({key:m.key,carry:!!m.carry,sets:set(m.sets),rotation:rot(m.rotation),weaponName:str(m.weaponName,100),asif:asif(m.asif)}))})),
    lim:{chars,never:arr(x.lim?.never,500).map(piece).filter(Boolean)},opts:tidy({fight:KINDS[o.fight]?o.fight:undefined,res:tidy(Object.fromEntries(ELES.map(e=>[e,n(obj(o.res)[e],-100,300)]))),ping:n(o.ping,0,500),level:n(o.level,1,120),resist:n(o.resist,-100,300),targets:n(o.targets,1,5),duration:n(o.duration,20,300),minLevel:n(o.minLevel,1,90),shatter:b('shatter'),quests:b('quests'),particles:b('particles'),fullEnergy:b('fullEnergy'),weapons:b('weapons'),sustain:b('sustain'),share:b('share')}),noSets:set(o.noSets),
    three:{mode:t.mode==='proven'?'proven':'sim',carries:arr(t.carries).filter(key),exclude:arr(t.exclude,150).filter(key),goal:['bosses','weakest','total'].includes(t.goal)?t.goal:'bosses'},sug:{carry:key(g.carry)?g.carry:null,must:arr(g.must,3).filter(key),exclude:arr(g.exclude,150).filter(key)}};
  out.dropped=dropped;return out}
const droppedText=x=>x.dropped?`${x.dropped} rotation${x.dropped>1?'s':''} with raw simulator code left out for safety; the usual one is used instead. `:'';
const saveSetup=(name,data)=>{setups=[{...data,name,saved:new Date().toISOString().slice(0,10)},...setups.filter(s=>s.name!==name)].slice(0,40);keep('setups',setups)};
function useSetup(raw,shared){const x=cleanSetup(raw,!shared),own=k=>C(k)?.sim;saveSetup('Before loading \u201c'+x.name.replace(/^Before loading /,'').replace(/[\u201c\u201d]/g,'')+'\u201d',setupNow(''));
  if(shared){for(const[k,v]of Object.entries(lim.chars)){const mine=Object.fromEntries(['weapon','locks'].filter(y=>v[y]).map(y=>[y,v[y]]));if(Object.keys(mine).length)x.lim.chars[k]={...x.lim.chars[k],...mine}}x.lim.never=lim.never}
  teams=unpackTeams(x.teams);lim=x.lim;Object.assign(opts,{res:{}},x.opts,{noSets:x.noSets});three={...three,...x.three,carries:x.three.carries.filter(own),exclude:x.three.exclude.filter(own)};if(!shared)sug={carry:own(x.sug.carry)?x.sug.carry:null,must:x.sug.must.filter(own),exclude:x.sug.exclude.filter(own)};
  fitFight(x.opts.fight?opts:Object.assign(opts,{fight:null}));results={};keep('results',results);if(!teams.length)firstTeams();tab='compare';draw()}
const code=x=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(x)))).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,'');
const decode=t=>JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(t.replaceAll('-','+').replaceAll('_','/')),c=>c.charCodeAt(0))));
const linkFor=x=>(window.browserApi?location.origin+location.pathname:'https://madham97.github.io/genshin-team-optimizer/web/')+'#setup='+code(forOthers(x));
function offer(){const no=()=>{incoming=null;draw()};let x;try{x=S.roster?cleanSetup(incoming):null}catch(e){return el('section',{class:'card'},el('p',{},'The shared link could not be read. '+e.message),el('button',{onclick:no},'Close'))}
  if(!x)return el('section',{class:'card'},el('p',{},'Somebody shared a setup with you. Load your roster below to use it with your own characters.'));
  const keys=[...new Set(x.teams.flatMap(t=>t.members.map(m=>m.key)))],miss=keys.filter(k=>!C(k)).map(k=>k.replace(/([a-z])([A-Z])/g,'$1 $2'));
  return el('section',{class:'card',style:'display:grid;gap:10px'},el('h3',{},`Shared setup: ${x.name}`),el('p',{},x.teams.map(t=>`${t.name}: ${t.members.map(m=>C(m.key)?.name||m.key).join(', ')||'empty'}`).join('. ')+'.'),miss.length?el('p',{},el('strong',{},'You do not have: '),miss.join(', ')+'.'):null,
    x.dropped?el('p',{},droppedText(x)):null,
    el('p',{class:'dim small'},'Loading it replaces your current teams, limits and fight settings. Yours are saved first under Saved setups, and your locked gear stays.'),el('div',{class:'row'},el('button',{class:'main',onclick:()=>{const y=incoming;incoming=null;useSetup(y,true)}},'Load it'),el('button',{onclick:no},'Ignore')))}
function vSetups(){
  head('Saved setups','A setup is your teams, build limits, settings and three-team choices. They are stored in this browser only.');
  const name=el('input',{type:'text',placeholder:'Name','aria-label':'Setup name',maxlength:60}),msg=el('p',{class:'dim',role:'status'});
  const file=el('input',{type:'file',accept:'.json,application/json',hidden:true,onchange:async e=>{try{const x=cleanSetup(JSON.parse(await e.target.files[0].text()));saveSetup(x.name,{...x,opts:{...x.opts,noSets:x.noSets}});const n=droppedText(x);draw();if(n)$('main [role=status]').textContent=n}catch(x){msg.textContent=x instanceof SyntaxError?'That file is not a saved setup.':x.message}}});
  main.append(el('section',{class:'card',style:'display:grid;gap:10px'},el('div',{class:'row'},name,el('button',{class:'main',onclick:()=>{const n=name.value.trim()||'Setup '+(setups.length+1);saveSetup(n,setupNow(n));draw()}},'Save what I have now'),el('button',{onclick:()=>file.click()},'Open a setup file'),file),msg));
  setups.forEach(s=>{const out=el('div');main.append(el('section',{class:'card'},el('div',{class:'row between'},el('div',{},el('h3',{},s.name),el('p',{class:'dim small'},`${s.saved||''}: ${s.teams.map(t=>t.name).join(', ')}`)),
    el('div',{class:'row'},el('button',{onclick:()=>useSetup(s)},'Load'),el('button',{onclick:async()=>{const l=linkFor(s);let ok=false;try{await navigator.clipboard.writeText(l);ok=true}catch{}
        out.replaceChildren(el('p',{class:'small',style:'margin:8px 0 4px'},(ok?'Link copied. ':'Copy this link. ')+'It holds teams, limits, playstyles and fight settings. Your roster, locked gear and what-if levels are not in it.'),el('input',{type:'text',readonly:true,value:l,'aria-label':'Link to share',style:'width:100%',onfocus:e=>e.target.select()}))}},'Share a link'),
      el('button',{onclick:()=>{const a=el('a',{href:URL.createObjectURL(new Blob([JSON.stringify({...s,v:1})],{type:'application/json'})),download:'setup-'+s.name.replace(/[^\w-]+/g,'-')+'.json'});a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}},'Save as file'),
      el('button',{class:'quiet',onclick:()=>{setups=setups.filter(x=>x!==s);keep('setups',setups);draw()}},'Delete'))),out))});
  if(!setups.length)main.append(el('p',{class:'dim'},'Nothing saved yet.'))}

// ---- results
const COL=['#4f7be0','#d98032','#3f9c74','#a765c4'];
let moved=load('moved',{});
const lowTrust=t=>G(t.chars.find(c=>c.carry)?.key)?.trust==='low';
const verdict=(b,low)=>low&&b.verdict!=='clears'?['','Cannot judge']:({clears:['good','Should clear'],close:['mid','Close']})[b.verdict]||['bad','Too slow'];
// The fight clock: how much of the time limit the kill takes. The mark is the limit, the end of the track is 1.5 times the limit.
function clock(b,low,tip=true,name=true){const[c,w]=verdict(b,low),part=Math.min(b.time/b.limit/1.5,1)*100,time=b.time>600?'over 10 minutes':`about ${Math.round(b.time)} s of ${b.limit} s`;
  return el('div',{class:'boss '+c+(name?'':' lone')},name?el('strong',{},b.name):null,el('div',{class:'clock',role:'img','aria-label':`${b.name}: ${time}`},el('i',{style:`width:${part}%`}),el('b',{title:`Time limit: ${b.limit} seconds`})),el('span',{class:'num'},time),el('span',{class:'tag '+c},w),
    tip?el('p',{class:'dim small'},b.proven?el('strong',{},'Others have cleared with these four. '):null,b.tip):null)}
function planSummary(ts){const v=ts.map(t=>verdict(t.bossCheck[0],lowTrust(t))),n=v.filter(x=>x[0]==='good').length,close=ts.filter((t,i)=>v[i][0]==='mid').map(t=>t.name),slow=ts.filter((t,i)=>v[i][0]==='bad').map(t=>t.name),what=ts.filter((t,i)=>!v[i][0]).map(t=>t.name),list=x=>x.join(x.length>2?', ':' and ');
  return[n===ts.length?`All ${n} teams should clear`:close.length&&ts.every((t,i)=>v[i][0]&&t.bossCheck[0].time<=t.bossCheck[0].limit)?`All ${ts.length} should finish in time, but ${list(close)} ${close.length>1?'are':'is'} close`:[n?`${n} of ${ts.length} should clear`:'',close.length?`${list(close)} ${close.length>1?'are':'is'} close`:'',slow.length?`${list(slow)} ${slow.length>1?'are':'is'} too slow`:'',what.length?`${list(what)} cannot be judged`:''].filter(Boolean).join('. ')+'.',
    slow.length?'The bosses here are the hardest ones, in Dire difficulty. Lower difficulties need much less damage.':close.length?'Close means there is little room for mistakes.':'']}
function show(k){const o=$('#out');if(!o)return;const r=results[k];o.replaceChildren();if(!r)return;if(r.fail){o.append(el('div',{class:'card error',role:'alert'},r.fail));return}
  if(k==='build')return showBuild(o,r);
  if(k==='upgrade')return showUpgrade(o,r);
  if(k==='advice')return showAdvice(o,r);
  if(k==='clean')return showClean(o,r);
  if(k==='energy')return showEnergy(o,r);
  if(k==='pull')return showPull(o,r);
  const plan=k==='three'&&r.teams.every(t=>t.bossCheck?.length),ts=k==='three'||k==='plan'?r.teams:[...r.teams].sort((a,b)=>b.dps-a.dps),top=Math.max(...ts.map(t=>t.dps)),took=r.seconds?`${num(r.sims)} setups simulated in ${r.seconds} seconds. ${r.fight||''}`:'';
  if(plan){const[a,b]=planSummary(ts);o.append(el('section',{class:'card summary'},el('h2',{},a),b?el('p',{class:'dim'},b):null,el('div',{class:'bosses'},ts.map((t,i)=>{const x=clock(t.bossCheck[0],lowTrust(t),false);x.append(el('button',{class:'quiet small who',onclick:()=>$('#team'+i).scrollIntoView({block:'start'})},t.chars.map(c=>c.name).join(', ')));return x})),el('p',{class:'dim small'},`The mark on each bar is the time limit. Times are rough. ${took}`)))}
  else{o.append(el('h2',{},'Results'),el('p',{class:'lead'},took));
    if(ts.length>1)o.append(el('section',{class:'card'},ts.map(t=>el('div',{class:'rank'},el('span',{},t.name),el('div',{class:'track',role:'img','aria-label':t.chars.map(c=>c.name+' '+num(c.dps)).join(', ')},[...t.chars].sort((a,b)=>b.dps-a.dps).map((c,i)=>el('i',{style:`width:${c.dps/top*100}%;background:${COL[i]}`,title:`${c.name}: ${num(c.dps)}`}))),el('strong',{class:'num'},num(t.dps))))))}
  ts.forEach((t,i)=>{const c=card(t,k,plan);c.id='team'+i;o.append(c)})}
// What has to change hands before the fight, as a list to tick off in the game
function toEquip(t){const rows=t.chars.map(c=>{const mine=G(c.key),w=c.weapon&&!c.weapon.new&&mine&&c.weapon.id!==mine.weapon?[{id:'w'+c.weapon.id,what:'Weapon',text:`${c.weapon.name} R${c.weapon.refine}`,from:S.roster.chars.find(x=>x.weapon===c.weapon.id)?.name}]:[];
    return[c,w.concat([...c.artifacts].sort((a,b)=>ORDER.indexOf(a.slot)-ORDER.indexOf(b.slot)).filter(a=>a.location!==c.key).map(a=>({id:a.id,what:SLOT[a.slot],text:`${a.setName}, ${stat(a.main)}`,more:`level ${a.level}: ${a.subs.map(([s,v])=>`${stat(s)} ${v}`).join(', ')}`,from:a.location&&(C(a.location)?.name||a.location)})))]}).filter(([,l])=>l.length);
  const n=rows.reduce((a,[,l])=>a+l.length,0);if(!n)return el('p',{class:'small dim'},'Everything is already equipped.');
  const left=()=>n-rows.reduce((a,[c,l])=>a+l.filter(x=>moved[x.id+'>'+c.key]).length,0),count=el('strong',{},''),tell=()=>{const l=left();count.textContent=l?`What to equip: ${l} ${l>1?'pieces':'piece'} to move`:'What to equip: all done'};tell();
  return el('details',{class:'equip'},el('summary',{},count),el('div',{class:'equipgrid'},rows.map(([c,l])=>el('div',{},el('h4',{class:'name'},dot(c.ele),el('span',{},c.name)),l.map(x=>{const id=x.id+'>'+c.key;
    return el('label',{class:'tick'},el('input',{type:'checkbox',checked:!!moved[id],onchange:e=>{e.target.checked?moved[id]=1:delete moved[id];keep('moved',moved);tell()}}),el('span',{},el('strong',{},x.what+': '),x.text,el('em',{class:x.from?'':'dim'},x.from?' from '+x.from:' from your bag'),x.more?el('small',{class:'dim'},x.more):null))})))))}
function playOrder(t){const main=t.chars.find(c=>c.carry),sup=t.chars.filter(c=>c!==main),first=main?.rotation.includes('>>')?inWords(main.rotation.split('>>')[0]):null;
  return el('section',{class:'play'},el('h4',{},'How to play it'),el('ol',{},first?el('li',{},el('strong',{},main.name),' ',first):null,sup.map(c=>el('li',{title:c.rotation.includes('`')?null:c.rotation},el('strong',{},c.name),' ',howTo(c))),
      main?el('li',{title:main.rotation.includes('`')?null:main.rotation},el('strong',{},main.name),' ',first?howTo(main).replace(/^.*supports, (then )?/i,'').replace(/^./,x=>x.toUpperCase()):howTo(main),el('span',{class:'dim'},' (stays on the field)')):null),el('p',{class:'dim small'},'Then start again from the top. Skip a skill or burst that is not ready.'))}
function card(t,k,plan){const rk=[...t.chars].sort((a,b)=>b.dps-a.dps),low=lowTrust(t),carry=t.chars.find(c=>c.carry);
  return el('section',{class:'card team'},el('div',{class:'row between'},el('h3',{},t.name),(k==='suggest'||k==='plan')&&t.known?el('span',{class:'tag'},'Used by real players'):null,k==='suggest'?el('button',{class:'small',style:'margin-left:auto',onclick:()=>{bld.key=carry.key;bld.members=t.chars.map(c=>({key:c.key,carry:c.carry}));tab='build';draw();scrollTo(0,0)}},'Use in Best build'):null,
    ['compare','suggest','plan'].includes(k)?el('button',{class:'small',onclick:()=>toUpgrade(t)},'What to upgrade'):null,k==='compare'||t.chars.some(c=>c.weapon?.new||!C(c.key))?null:el('button',{class:'small',onclick:()=>{teams.push({name:t.name,gear:'best',members:t.chars.map(c=>({key:c.key,carry:c.carry,weapon:c.weapon?.id,...(t.spec?.find(m=>m.key===c.key)?.asif&&Object.keys(t.spec.find(m=>m.key===c.key).asif).length?{asif:t.spec.find(m=>m.key===c.key).asif}:{})}))});tab='compare';draw();scrollTo(0,0)}},'Add to compare')),
   plan&&t.bossCheck?el('div',{class:'bosses'},t.bossCheck.map(b=>clock(b,low,true,b.name!==t.name))):null,
   low?el('p',{class:'small'},el('strong',{},k==='three'?'Do not judge this team by its times. ':'This team is probably stronger than shown. '),G(carry.key).trustNote):null,
   el('div',{class:'row dpsline'},el('span',{},el('span',{class:'dps'},num(t.dps)),el('span',{class:'dim'},' team DPS')),t.low?el('span',{class:'dim small',title:'The lowest of three simulated timings, from quick to slow play'},`at least ${num(t.low)} with slower timing`):null,t.estimate?el('span',{class:'tag mid',title:'Uses characters or gear that gcsim does not have yet'},'Estimate'):null,t.sustain?null:el('span',{class:'tag bad'},'No healer or shield'),trustTag(G(carry?.key)),t.chars.some(c=>c.whatIf)?el('span',{class:'tag mid',title:t.chars.filter(c=>c.whatIf).map(c=>`${c.name}: ${c.whatIf}`).join('. ')},'What if'):null),
   el('div',{class:'members'},t.chars.map(c=>el('div',{class:'mem',style:`border-color:${COL[rk.indexOf(c)]}`},el('div',{class:'row between',style:'flex-wrap:nowrap'},el('span',{class:'name'},dot(c.ele),el('span',{title:c.name},c.name)),el('span',{class:'num',title:'DPS'},num(c.dps))),
     el('p',{class:'dim small'},(C(c.key)?'':'Not owned yet. ')+(c.carry?'Stays on the field':'Support')),c.whatIf?el('p',{class:'small'},el('strong',{},'What if: '),c.whatIf):null,el('p',{class:'small'},c.weapon?`${c.weapon.name} R${c.weapon.refine}${c.weapon.new?' (not owned yet)':''}`:'No weapon'),el('p',{class:'small'},c.sets),
     el('p',{class:'dim small'},`CRIT ${pct(c.stats.critRate_)} / ${pct(c.stats.critDMG_)}, ER ${pct(c.stats.enerRech_)}`+(c.stats.eleMas>40?`, EM ${num(c.stats.eleMas)}`:'')),c.limits?el('p',{class:'small'},el('span',{class:'tag good',title:c.limits},'Limits met')):null,
     el('details',{},el('summary',{},'Artifacts and damage'),el('ul',{},[...c.artifacts].sort((a,b)=>ORDER.indexOf(a.slot)-ORDER.indexOf(b.slot)).map(a=>el('li',{},el('strong',{},`${SLOT[a.slot]}: ${stat(a.main)}`),el('br'),a.setName,el('br'),el('span',{class:'dim'},a.subs.map(([k,v])=>`${stat(k)} ${v}`).join(', ')),a.location&&a.location!==c.key?el('span',{class:'dim'},el('br'),'Now on '+(C(a.location)?.name||a.location)):null,pieceButtons(c,a))),
       c.abils.map(([n,d])=>el('li',{class:'row between'},el('span',{},n),el('span',{class:'num'},num(d))))))))),
   playOrder(t),toEquip(t),
   t.gaps?.length?el('p',{class:'small'},'Compared to the recorded clear: '+t.gaps.join('. ')+'.'):null,
   (k==='suggest'||k==='plan'||k==='pull'&&!C(carry?.key))&&carry&&carry.dps<t.dps/3?el('p',{class:'small'},el('strong',{},`Only ${Math.round(carry.dps/t.dps*100)}% of this damage is from ${carry.name}. `),`Most comes from ${[...t.chars].filter(c=>c!==carry).sort((a,b)=>b.dps-a.dps).slice(0,2).map(c=>c.name).join(' and ')}.`):null,
   t.recorded?.length?el('p',{class:'small dim'},'Recorded runs with these four: ',t.recorded.map(x=>`${num(x.dps)} (${x.cons})`).slice(0,3).join('; ')+'. Strong players reach about 1.3 to 1.5 times the simulated number.'):null)}
const fail=m=>{const k=tab;results[k]={fail:m};show(k)};
async function run(kind,p,key){key=key||kind;results[key]=null;saveAll();
  try{jobId=(await api('/api/start',{kind,...p,limits:sendLimits(),settings:{...opts,...enemy(key==='three'?'stygian':opts.fight)}})).id}catch(e){results[key]={fail:e.message};return draw()}
  const fight=key==='three'?'':fightText(opts.fight);draw();$('#job').hidden=false;const id=jobId,t0=Date.now();
  while(jobId===id){let j;try{j=await api('/api/job?id='+id)}catch{j={done:true,error:'The app has stopped. Start it again and reload this page.'}}
    $('#job i').style.width=(j.progress||0)*100+'%';{const s=Math.round((Date.now()-t0)/1000);$('#job p').textContent=`${j.text||'Working'} (${s<60?s+' s':Math.floor(s/60)+' min '+s%60+' s'})`}
    if(j.done){jobId=null;results[key]=j.error?{fail:j.error}:{...j.result,fight};if(!j.error)keep('results',results);$('#job').hidden=true;draw();$('#out')?.scrollIntoView({block:'start'});break}
    await new Promise(r=>setTimeout(r,400))}}
$('#stop').onclick=()=>api('/api/stop',{});
function readLink(){const m=location.hash.match(/^#setup=([\w-]+)$/);if(!m)return;try{incoming=decode(m[1])??{}}catch{incoming={}}history.replaceState(null,'',location.pathname+location.search);if(S)draw()}
readLink();addEventListener('hashchange',readLink);
api('/api/state').then(s=>{S=s;if(S.roster)fitRoster();draw()}).catch(e=>main.replaceChildren(el('p',{},e.message)));
