"""Made-up accounts of very different sizes, for testing. Nothing here comes from a real roster.
Run: python tools/accounts.py <output folder> <project folder>"""
import json,random,sys
S,R=sys.argv[1:3]; g=json.load(open(R+'/data/game.json',encoding='utf-8'))
by={}
for k,w in g['weapons'].items():
    if w['sim']: by.setdefault((w['type'],w['rarity']),[]).append(k)
roll=dict(hp=254,atk=16.5,hp_=5,atk_=5,def_=6.2,eleMas=20,enerRech_=5.5,critRate_=3.3,critDMG_=6.6); roll['def']=19.7
mains=dict(flower=['hp'],plume=['atk'],sands=['atk_']*3+['hp_']*2+['enerRech_','eleMas','def_'],goblet=['atk_','hp_']+[e+'_dmg_' for e in 'pyro hydro cryo electro anemo geo dendro'.split()],circlet=['critRate_','critDMG_']*2+['atk_','heal_','hp_'])
def acc(name,keys,lv,arts,alv,sets,seed,five=.4,cons=0,odd=False):
    random.seed(seed); cs=[];ws=[];as_=[]
    for k in keys:
        assert k in g['chars'],k
        l=random.choice(lv); asc=min(6,max(0,(l-10)//10)) if l>40 else 1; t=max(1,min(9,l//10))
        cs.append(dict(key=k,level=l,ascension=asc,constellation=cons if g['chars'][k]['rarity']==5 else random.randint(cons,6),talent=dict(auto=random.randint(1,t),skill=t,burst=t)))
        r=5 if random.random()<five else 4 if l>45 else 3; ty=g['chars'][k]['weapon']
        ws.append(dict(key=random.choice(by.get((ty,r)) or by[ty,4]),level=l,ascension=asc,refinement=1,location=k,lock=False))
    for sl,m in mains.items():
        for _ in range(arts//5):
            mm=random.choice(m); L=random.choice(alv); sub=random.sample([x for x in roll if x!=mm],4 if L>3 else 3); n=[1]*len(sub)
            for _ in range(L//4): n[random.randrange(len(n))]+=1
            as_.append(dict(setKey=random.choice(sets),slotKey=sl,mainStatKey=mm,level=L,rarity=5 if random.random()<.8 else 4,location=random.choice(keys) if random.random()<.5 else '',lock=False,substats=[dict(key=x,value=round(roll[x]*q,1)) for x,q in zip(sub,n)]))
    seen=set()
    for a in as_:                      # one piece per slot on a character
        if (a['location'],a['slotKey']) in seen: a['location']=''
        seen.add((a['location'],a['slotKey']))
    if odd:
        cs[0].pop('talent'); ws[1]['location']=''; cs.append(dict(key='SomebodyNew',level=90,constellation=0,ascension=6,talent={})); as_.append(dict(setKey='BrandNewSet',slotKey='flower',mainStatKey='hp',level=20,rarity=5,location='',substats=[])); as_[0]['substats'].append(dict(key='',value=0)); ws.append(dict(key='UnknownSword',level=90,ascension=6,refinement=1,location=''))
    json.dump(dict(format='GOOD',version=2,source='synthetic',characters=cs,weapons=ws,artifacts=as_),open(f'{S}/acc_{name}.json','w')); print(name,len(cs),'chars',len(as_),'artifacts')
old='EmblemOfSeveredFate CrimsonWitchOfFlames ViridescentVenerer NoblesseOblige BlizzardStrayer GildedDreams DeepwoodMemories GoldenTroupe MarechausseeHunter TenacityOfTheMillelith HeartOfDepth GladiatorsFinale'.split()
acc('mid','HuTao RaidenShogun Neuvillette KamisatoAyaka Nahida Xingqiu Xiangling Bennett Sucrose Yelan Zhongli KaedeharaKazuha Fischl Kaeya Barbara Diona Rosaria KukiShinobu Furina Charlotte Beidou Shenhe Collei Yaoyao Mona'.split(),[80,80,90,90],300,[16,20,20],old,1)
acc('small','Diluc Noelle Xiangling Bennett Xingqiu Kaeya Lisa Barbara Fischl Sucrose TravelerAnemo Beidou Ningguang Razor Collei Chongyun'.split(),[50,60,60,70,70,80],90,[4,8,12,16,20],old[:6],2,five=.1)
acc('new','TravelerAnemo Amber Kaeya Lisa Barbara Noelle Xiangling'.split(),[20,30,40],22,[0,4,8],['Instructor','TheExile','Berserker'] if 'Berserker' in g['sets'] else ['Instructor','TheExile'],3,five=0)
acc('odd','Ganyu Zhongli Xingqiu Bennett Keqing Jean Diona Sucrose Fischl Xiangling Yanfei Kaeya Mona Venti'.split(),[80,90],150,[16,20],old,4,odd=True)
acc('mavuika','Mavuika Citlali Bennett Sucrose Iansan Xilonen Mualani Mona Varka Prune Chevreuse Diona Rosaria Fischl Xiangling Nicole Furina'.split(),[80,90],200,[20],old+['ObsidianCodex','ScrollOfTheHeroOfCinderCity'],5)
acc('whale',[k for k,v in g['chars'].items() if v['sim']],[90],1100,[20],[k for k,v in g['sets'].items() if v['sim'] and v.get('rarity',5)==5][:60],6,five=1,cons=6)
