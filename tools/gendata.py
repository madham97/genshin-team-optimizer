import json,re,os,glob
R='/root/gc/'; S=R+'src/'; D=R+'go-src/libs/gi/stats/Data/'
def short(f):
    t=open(S+f'pkg/shortcut/{f}.dm.go').read() if 0 else open(S+'pkg/shortcut/'+f).read()
    return dict(re.findall(r'"([^"]+)":\s+keys\.(\w+)',t))
def canon(f,al):  # const -> canonical string via catalog Key
    t=open(S+'pkg/catalog/'+f).read()
    return dict(re.findall(r'\tkeys\.(\w+): \{\s*Id:\s*\d+,(?:[^{}]*?)Key:\s*"([^"]+)"',t))
cs,ws,ss=short('character.dm.go'),short('weapon.dm.go'),short('artifact.dm.go')
cc,cw=canon('character.dm.go',cs),canon('weapon.dm.go',ws)
print(len(cs),len(cc),len(ws),len(cw))
t=open(S+'pkg/catalog/artifact.dm.go').read(); ca=dict(re.findall(r'\tkeys\.(\w+): \{\s*SetId:\s*\d+,(?:[^{}]*?)Key:\s*"([^"]+)"',t))
curve={k:{int(a):b for a,b in v.items()} if isinstance(v,dict) else v for k,v in json.load(open(D+'expCurve.json')).items()} if os.path.exists(D+'expCurve.json') else {}
if not curve: curve=json.load(open(D+'Characters/expCurve.json'))
wc=json.load(open(D+'Weapons/expCurve.json')) if os.path.exists(D+'Weapons/expCurve.json') else curve
def cv(c,k,l): 
    x=c[k]; return x[str(l)] if isinstance(x,dict) and str(l) in x else x[l]
loc=glob.glob(R+'go-src/libs/gi/dm-localization/assets/locales/en/*Names*'); names={}
for f in loc: names.update({os.path.basename(f):json.load(open(f))})
def nm(k,part):
    for f,d in names.items():
        if part in f and k in d: return d[k]
    return re.sub(r'(?<=[a-z])(?=[A-Z])',' ',k)
heal,shield=set(),set()
def dirof(k):
    p=S+'internal/characters/'+k
    return p if os.path.isdir(p) else None
chars={}
for p in sorted(glob.glob(D+'Characters/*/data.json')):
    k=p.split('/')[-2]
    if k=='Traveler' or re.match(r'Traveler\w+[FM]$',k) and k.endswith('M'): continue
    g=re.sub(r'^(Traveler\w+)F$',r'\1',k); j=json.load(open(p)); 
    const=cs.get(g.lower()); sim=cc.get(const)
    if const and not sim: sim=g.lower()
    if g.startswith('Traveler') : sim='lumine'+g[8:].lower() if 'lumine'+g[8:].lower() in cs else None
    asc=j['ascensionBonus']; ax=[(a,v[-1]) for a,v in asc.items() if a not in('hp','atk','def')]
    base={}
    for c in j['lvlCurves']:
        if c['key'] in('hp','atk','def'): base[c['key']]={str(l):round(c['base']*cv(curve,c['curve'],l)+asc[c['key']][a],1) for l,a in((70,5),(80,6),(90,6))}
    src=''
    d=dirof(sim) if sim else None
    if g.startswith('Traveler') and sim: d=S+'internal/characters/traveler/'+g[8:].lower(); d=d if os.path.isdir(d) else None
    if d: src=''.join(open(x).read() for x in glob.glob(d+'/**/*.go',recursive=True) if '_test' not in x)
    chars[g]=dict(name=nm(g,'char'),sim=sim,ele=j['ele'] if 'ele' in j else g[8:].lower(),weapon=j['weaponType'],rarity=j['rarity'],base=base,asc=dict(ax),
      heal='Player.Heal(' in src,shield='Shields.Add(' in src,unofficial=g in('Anastasya','Danica'))
weps={}
for p in glob.glob(D+'Weapons/*/*/data.json'):
    k=p.split('/')[-2]; j=json.load(open(p)); m=j['mainStat']; s=j.get('subStat'); const=ws.get(k.lower())
    ml=[20,40,50,60,70,80,90]; f=lambda l,a:round(m['base']*cv(wc,m['curve'],l)+j['ascensionBonus']['atk'][min(a,len(j['ascensionBonus']['atk'])-1)],1)
    try: b={str(l):f(l,a) for l,a in((70,5),(80,6),(90,6))}
    except Exception: b={'70':f(70,4),'80':f(70,4),'90':f(70,4)}
    sub=[s['type'],round(s['base']*cv(wc,s['curve'],90 if j['rarity']>2 else 70),4)] if s else None
    weps[k]=dict(name=nm(k,'weapon'),sim=cw.get(const) or (k.lower() if const else None),type=j['weaponType'],rarity=j['rarity'],base=b,sub=sub,unofficial=k in('Silverdawn','TorrentsOfSpring'))
an=names['artifactNames_gen.json']; sets={}
for k,v in an.items():
    if isinstance(v,str): sets[k]=dict(name=v,sim=ca.get(ss.get(k.lower())) or (k.lower() if k.lower() in ss else None))
am=0 #(open(D+'Artifacts/artifact_main.json'))
if 0: main={k:round(v['5'][20] if isinstance(v,dict) else v[5][20],4) for k,v in am['5' if '5' in am else 5].items()}

j=json.load(open(D+'Characters/Traveler/data.json')); base={}
for c in j['lvlCurves']:
    if c['key'] in('hp','atk','def'): base[c['key']]={str(l):round(c['base']*cv(curve,c['curve'],l)+j['ascensionBonus'][c['key']][a],1) for l,a in((70,5),(80,6),(90,6))}
for e in 'Anemo Cryo Dendro Electro Geo Hydro Pyro'.split():
    chars['Traveler'+e]=dict(name=f'Traveler ({e})',sim='lumine'+e.lower(),ele=e.lower(),weapon='sword',rarity=5,base=base,asc={a:v[-1] for a,v in j['ascensionBonus'].items() if a not in base},heal=False,shield=False,unofficial=False)
chars['Anastasya']['name']='Tsaritsa'
json.dump(dict(chars=chars,weapons=weps,sets=sets),open(R+'app/data/game.json','w'),indent=0)
print(len(chars),[c for c in chars if not chars[c]['sim']]); print(len(weps),[w for w in weps if not weps[w]['sim']][:40]); print(len(sets),[s for s in sets if not sets[s]['sim']])
print(list(chars.items())[5],weps['Silverdawn'],[c for c in chars if chars[c]['heal']],[c for c in chars if chars[c]['shield']])
