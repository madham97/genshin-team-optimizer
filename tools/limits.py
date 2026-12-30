"""Checks build limits against trying every combination.
Run: python tools/limits.py <project folder> <export file, for example one from tools/accounts.py> <seed>"""
import sys,json,random,itertools
root,acc,seed=sys.argv[1:4]; sys.path.insert(0,root); random.seed(int(seed))
from gto.optimizer import Optimizer,Limit,UserError; from gto.roster import Roster,GAME,SLOTS; from gto.build import candidates,sheet,meets,reach,why_not,styles,Scorer,total
g=json.load(open(acc,encoding='utf-8'))
ok=bad=imp=0; words={}
for t in range(60):
    arts=random.sample(g['artifacts'],min(45,len(g['artifacts'])))       # small enough to try every combination
    r=Roster(dict(g,artifacts=arts),0); k=random.choice([k for k in r.chars if GAME['chars'][k]['sim']]); ids=list(r.artifacts)
    lim={}
    if random.random()<.7: lim['er']=random.choice([110,130,150,180,220,260])
    if random.random()<.6: lim['cr']=random.choice([20,40,60,80])
    if random.random()<.3: lim['mains']={random.choice(['sands','goblet','circlet']):random.sample(['atk_','hp_','eleMas','enerRech_','critRate_','critDMG_','pyro_dmg_'],3)}
    if random.random()<.25: lim['sets']=random.sample(sorted({a.set for a in r.artifacts.values()}),2)
    if random.random()<.25: a=random.choice(list(r.artifacts.values())); lim['locks']={a.slot:a.id}
    if not lim: continue
    o=Optimizer(r,None,limits={k:lim},never=[i for i in random.sample(ids,4) if i not in lim.get('locks',{}).values()]); m=o.make(k,carry=True)
    combos=itertools.product(*[[a.id for a in r.artifacts.values() if a.slot==s and a.id not in m.avoid] for s in SLOTS])
    truth=[c for c in combos if meets(m,c)]
    c=candidates(m,(),(0,20,45),styles(m))
    if any(not meets(m,x[1]) for x in c): bad+=1; print('BROKEN LIMIT',k,lim)
    if bool(truth)!=bool(c): bad+=1; print('MISMATCH',k,lim,len(truth),len(c))
    if truth:
        ok+=1; sc=Scorer(m,m.er); f=lambda i: sc(total(r,i)); q=max(f(x[1]) for x in c)/max(map(f,truth)); words.setdefault('q',[]).append(q)
    elif not c: imp+=1; w=why_not(m); words.setdefault('w',[]).append(w)
q=sorted(words.get('q',[1])); print(seed,'possible',ok,'impossible',imp,'wrong',bad,'| quick score vs best possible: worst',round(q[0],3),'median',round(q[len(q)//2],3)); print('\n'.join(sorted(set(words.get('w',[])),key=len)[-3:]))
