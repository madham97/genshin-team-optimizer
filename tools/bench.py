import sys,json; sys.path.insert(0,'/root/gc'); sys.path.insert(0,'/root/gc/app')
import os; os.chdir('/root/gc')
from cal import FX,run
from gto import profiles as P; PR=P.load()
R=dict(cr=.0331,cd=.0662,**{'atk%':.0496},er=.0551,em=19.82,**{'hp%':.0496})
def st(main,liq): return main+' '+FX+' '+' '.join(f'{k}={n*R[k]:.4f}' for k,n in liq.items())
D={'cr':11,'cd':14,'atk%':3}   # ~28 good rolls on top of the standard 20: very strong gear
AT='atk%=0.932'; 
def c(cons,tal,w,r,s,x): return (cons,tal,w,r,s,x)
SUP=st('er=0.518 atk%=0.466 cr=0.311',{'cr':8,'cd':8,'er':6})
B={
'anastasya':(0,'9,9,9','silverdawn',1,'disenchantmentindeepshadow',st(AT+' cr=0.311',D)),
'sandrone':(0,'10,9,9','athousandblazingsuns',1,'disenchantmentindeepshadow',st(AT+' cr=0.311',D)),
'odette':(0,'9,9,9','exaiphanesblade',5,'heartofthefurnace',st(AT+' cr=0.311',D)),
'alyosha':(6,'9,9,9','favoniuslance',5,'noblesseoblige',SUP),'danica':(0,'9,9,9','ultimateoverlordsmegamagicsword',5,'tenacityofthemillelith',SUP),
'sucrose':(6,'9,9,9','thrillingtalesofdragonslayers',5,'viridescentvenerer','em=561 '+st('',{'er':10,'em':4})),
'diona':(6,'9,9,9','favoniuswarbow',5,'tenacityofthemillelith',SUP),
'flins':(0,'9,9,9','staffofhoma',1,'nightoftheskysunveiling',st(AT+' cr=0.311',D)),'ineffa':(0,'9,9,9','deathmatch',5,'silkenmoonsserenade',st(AT+' cr=0.311',D)),
'columbina':(0,'9,9,9','sacrificialjade',5,'aubadeofmorningstarandmoon',st('hp%=0.932 cr=0.311',{'cr':11,'cd':14,'hp%':3})),
'arlecchino':(0,'10,9,9','deathmatch',5,'fragmentofharmonicwhimsy',st('atk%=0.466 pyro%=0.466 cr=0.311',D)),'bennett':(6,'9,9,9','favoniussword',5,'noblesseoblige',SUP),
'fischl':(6,'9,9,9','favoniuswarbow',5,'goldentroupe',st('atk%=0.466 electro%=0.466 cr=0.311',D)),'chevreuse':(6,'9,9,9','favoniuslance',5,'scrolloftheheroofcindercity',SUP),
'citlali':(0,'9,9,9','sacrificialfragments',5,'scrolloftheheroofcindercity','em=374 cr=0.311 '+st('',{'er':14,'em':4})),
'yaemiko':(1,'9,9,9','thewidsith',5,'disenchantmentindeepshadow',st(AT+' cr=0.311',D)),
}
KEY={v['sim']:k for k,v in json.load(open('app/data/game.json'))['chars'].items()}
import itertools
def cfgs(team,over,car):
    out=[]
    for perm in itertools.permutations(team[:-1]):
        order=list(perm)+[team[-1]]; o='options swap_delay=12 iteration=60 duration=120;\ntarget lvl=110 resist=0.1 pos=0,2.4 radius=2;\n'
        for n in order:
            x=list(B[n]); x[0]=over.get(n,x[0]); o+=f'{n} char lvl=90/90 cons={x[0]} talent={x[1]};\n{n} add weapon="{x[2]}" refine={x[3]} lvl=90/90;\n{n} add set="{x[4]}" count=4;\n{n} add stats {x[5]};\n'
        for cr in car:
            pre='';body=''
            for n in order:
                rot=cr if n==team[-1] else PR[KEY[n]]['support']
                if '>>' in rot: a,rot=rot.split('>>'); pre=P.to_gcsl(n,a)
                body+=P.to_gcsl(n,rot)
            out.append(o+f'active {order[-1] if pre else order[0]};\nwhile 1 {{ let s=f();\n{pre}{body} if f()==s {{ {order[-1]} attack; }} }}\n')
    return out
b3='`{k} charge[beams=3];`'
T=[(['alyosha','odette','sucrose','anastasya'],{},302553),(['danica','odette','alyosha','anastasya'],{},310726),(['danica','odette','alyosha','anastasya'],{'anastasya':2},433471),
(['alyosha','odette','diona','anastasya'],{'anastasya':2},363207),(['alyosha','odette','sucrose','sandrone'],{},291023),(['danica','odette','anastasya','sandrone'],{},329658),
(['ineffa','columbina','sucrose','flins'],{},190230),(['ineffa','columbina','sucrose','flins'],{'columbina':2},233480),(['fischl','chevreuse','bennett','arlecchino'],{},115053),(['fischl','chevreuse','bennett','arlecchino'],{'arlecchino':2},170704),(['citlali','bennett','sucrose','arlecchino'],{'arlecchino':1},201135)]
if __name__=='__main__':
    for t,ov,real in T:
        k=KEY[t[-1]]; car=[PR[k]['carry']]
        if k=='Sandrone': car+=['! E '+b3+' E Q '+b3+' E','! '+b3+' E Q '+b3+' E '+b3+' E']
        if k=='Arlecchino': car+=['E >> ! N1 C N4 N4 N4 N4','E >> ! D C N3 D N3 D N3 D N3 D N3 D N3 D N3 D']
        cs=cfgs(t,ov,car); r=run({str(i):x for i,x in enumerate(cs)}); g=[x for x in r.values() if not x.get('err')]
        if not g: print(t,[x['err'][:150] for x in r.values()][:1]); continue
        m=max(g,key=lambda x:x['dps']); print(f"{'/'.join(t):40}{ov} real {real} sim {m['dps']:.0f} ratio {real/m['dps']:.2f}",{q['name'][:5]:round(q['dps']/1000) for q in m['chars']})
