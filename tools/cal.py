import json,subprocess
# KQM-standard style stats: sands/goblet/circlet + 20 fixed substats + 20 rolled
FX='hp=4780 atk=311 def%=0.124 def=39.36 hp=507.88 hp%=0.0992 atk=33.08 atk%=0.0992 er=0.1102 em=39.64 cr=0.0662 cd=0.1324'
def st(main,liq): return main+' '+FX+' '+' '.join(f'{k}={n*v:.4f}' for k,n in liq.items() for v in [dict(cr=.0331,cd=.0662,**{'atk%':.0496},er=.0551,em=19.82)[k]])
AA='atk%=0.932'
P={
'anastasya':('0','9,9,9','jadevista',1,'disenchantmentindeepshadow',st(AA+' cd=0.622',{'cr':10,'cd':6,'atk%':2,'er':2})),
'danica':('0','9,9,9','ultimateoverlordsmegamagicsword',5,'tenacityofthemillelith',st('er=0.518 atk%=0.466 cr=0.311',{'cr':8,'cd':8,'er':4})),
'alyosha':('6','9,9,9','favoniuslance',5,'noblesseoblige',st('er=0.518 atk%=0.466 cr=0.311',{'cr':8,'cd':8,'er':4})),
'diona':('6','9,9,9','favoniuswarbow',5,'tenacityofthemillelith','hp=4780 atk=311 er=0.518 hp%=0.466 cr=0.311 '+st('',{'cr':8,'er':10})[len(' hp=4780 atk=311'):]),
'sucrose':('6','9,9,9','thrillingtalesofdragonslayers',5,'viridescentvenerer','em=561 '+st('',{'er':8,'em':2})),
'odette':('0','9,9,9','exaiphanesblade',5,'heartofthefurnace',st(AA+' cr=0.311',{'cr':8,'cd':8,'atk%':2,'er':2})),
'yaemiko':('1','9,9,9','thewidsith',5,'disenchantmentindeepshadow',st(AA+' cr=0.311',{'cr':8,'cd':8,'atk%':4})),
}
def cfg(team,rot,over={},it=150):
    o=f'options swap_delay=12 iteration={it} duration=100;\ntarget lvl=100 resist=0.1 pos=0,2.4 radius=2;\nenergy every interval=480,720 amount=1;\n'
    for n in team:
        c,t,w,r,s,x=over.get(n,P[n]); o+=f'{n} char lvl=90/90 cons={c} talent={t}'+(' +params=[revelation=1]' if n in('yaemiko','diona') else '')+f';\n{n} add weapon="{w}" refine={r} lvl=90/90;\n{n} add set="{s}" count=4;\n{n} add stats {x};\n'
    return o+f'active {team[0]};\n'+rot
Q=lambda n:f' if .{n}.burst.ready {{ {n} burst; }}\n'
S={'danica':' danica skill;\n','alyosha':' alyosha skill;\n'+Q('alyosha'),'diona':' diona skill[hold=1];\n'+Q('diona'),'sucrose':' sucrose skill;\n'+Q('sucrose'),'odette':' odette skill:2;\n'+Q('odette'),'yaemiko':' yaemiko skill:3;\n'}
def rot(sup,main): return 'for let i=0;i<6;i=i+1 {\n'+''.join(S[x] for x in sup)+(Q('danica') if 'danica' in sup else '')+main+'}\n'
MAIN=' anastasya skill[hold=1];\n if .anastasya.burst.ready { anastasya burst; anastasya attack:22; anastasya skill; } else { anastasya attack:20; }\n'
def run(cs):
    p=subprocess.run(['./app/engine/teamengine-linux','-shatter'],input='\n'.join(json.dumps({'id':k,'cfg':v}) for k,v in cs.items()),capture_output=True,text=True)
    r={j['id']:j for j in map(json.loads,p.stdout.splitlines())}
    if p.stderr: print(p.stderr[:500])
    return r
if __name__=='__main__':
    cs={}
    for sup in (['danica','alyosha','diona'],['alyosha','sucrose','diona'],['danica','alyosha','odette'],['danica','yaemiko','odette'],['danica','yaemiko','diona']):
        cs['+'.join(sup)]=cfg(sup+['anastasya'],rot(sup,MAIN))
    for k,j in run(cs).items(): print(k,j.get('err') or f"{j['dps']:.0f} sd{j['sd']:.0f}",[(c['name'],round(c['dps']),round(c['energy_wait'],1)) for c in j.get('chars',[])])
