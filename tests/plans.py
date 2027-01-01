"""Plans for made-up accounts with a pretend simulator that always answers the same.

The pretend simulator rewards stats a little and adds repeatable noise. Its numbers mean nothing, but a
different plan can only come from a change in the code or the data. tests/expected.json has the plans.
"""
import asyncio, copy, hashlib, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor

from gto import service
from gto.optimizer import TEAM_SETS, four
from gto.roster import Roster

HERE = os.path.dirname(os.path.abspath(__file__))


class Fake:
    def __init__(self):
        self.sims, self.asked = 0, hashlib.sha256()

    def run(self, cfgs, progress=None, stop=None):
        out = []
        for c in cfgs:
            self.sims += 1
            self.asked.update(c.encode())
            chars = re.findall(r'^(\w+) char lvl', c, re.M)
            tot = sum(float(x) for x in re.findall(r'(?:atk%|cr|cd|er|em)=([0-9.]+)', c))
            h = int(hashlib.md5(re.sub(r'iteration=\d+', '', c).encode()).hexdigest()[:8], 16) / 2 ** 32
            d = 100000 * (1 + tot / 400) * (1 + .1 * h)
            out.append(dict(dps=d, sd=1, min=d, max=d, chars=[dict(name=k, dps=d / len(chars), abils={'x': 1.0}) for k in chars], err=''))
            if c.startswith('# detail'):
                out[-1]['detail'] = dict(fights=30, dur=100, acts=[dict(t=i * 2.5, c=i // 4 % len(chars), a=a) for i, a in enumerate(['skill', 'attack', 'burst', 'swap'] * 10)],
                                         chars=[dict(cost=60, bursts=1 + 4 * h, first=20, raw=100, flat=5, gaps=[], **{'from': {'drop': 12.0, chars[0]: 50.0, 'favonius-' + chars[-1]: 9.0, 'silverdawn': 3.0}}) for _ in chars])
        return out


class Tool(service.Service):
    def engine(self, shatter):
        self.fake = Fake()
        return self.fake


def account(name):
    return json.load(open(os.path.join(HERE, 'accounts', name + '.json'), encoding='utf-8'))


def play(acc, kind, p):
    s = Tool()
    good = account(acc)
    s.roster = Roster(good)
    before = copy.deepcopy(s.roster.chars)
    if callable(p):
        p = p(s)
    p.setdefault('settings', {})
    i = s.start(kind, p)
    asyncio.run(s.work(i, kind, p))
    j = s.job(i)
    changed = s.roster.chars != before
    return s, p, j, changed


def plan(s, **more):
    r = s.state()['roster']
    return dict(dict(mode='sim', carries=r['picks'], exclude=[], minLevel=r['minLevel'], sustain=True, goal='bosses', weapons=False), **more)


def limited(s):
    """Every kind of build limit at once."""
    r, st = s.roster, s.state()['roster']
    a, b, c = st['picks']
    worn = r.equipped(a)
    piece = worn[0] if worn else next(iter(r.artifacts))
    never = [i for i in r.artifacts if i != piece][:5]
    chars = {a: dict(er=115, locks=[piece]), b: dict(cr=30, play=dict(field='E | Q | ! N3')), c: dict(mains=dict(sands=['enerRech_', 'atk_', 'hp_']), asif=dict(level=90, skill=10))}
    return plan(s, limits=dict(chars=chars, never=never))


CASES = {
    'small account, three teams': ('small', 'split', plan),
    'newer characters, three teams': ('newer', 'split', plan),
    'small account, build limits': ('small', 'split', limited),
    'newer characters, build limits': ('newer', 'split', limited),
    'small account, better weapons': ('small', 'compare', dict(weapons=True, teams=[dict(name='A', gear='best', members=[dict(key='Diluc', carry=True), dict(key='Xingqiu'), dict(key='Bennett'), dict(key='Sucrose')])])),
    'small account, best build': ('small', 'build', dict(key='Diluc', members=[dict(key='Diluc', carry=True), dict(key='Xingqiu'), dict(key='Bennett'), dict(key='Sucrose')], settings=dict(fight='general'))),
    'newer characters, best build for a support': ('newer', 'build', dict(key='Citlali', worn=False, members=[dict(key='Mavuika', carry=True), dict(key='Citlali'), dict(key='Bennett'), dict(key='Xilonen')], limits=dict(chars=dict(Citlali=dict(er=130))),
                                                                          settings=dict(fight='own', level=95, targets=2, res=dict(cryo=-.2, pyro=.5)))),
    'small account, upgrades': ('small', 'upgrade', dict(members=[dict(key='Diluc', carry=True), dict(key='Xingqiu'), dict(key='Bennett'), dict(key='Sucrose')], settings=dict(fight='general'))),
    'small account, artifact advice': ('small', 'advice', dict(members=[dict(key='Diluc', carry=True), dict(key='Xingqiu'), dict(key='Bennett'), dict(key='Sucrose')], settings=dict(fight='general'))),
    'small account, energy': ('small', 'energy', dict(members=[dict(key='Diluc', carry=True), dict(key='Xingqiu'), dict(key='Bennett'), dict(key='Sucrose')], settings=dict(fight='general'))),
    'newer characters, energy': ('newer', 'energy', dict(members=[dict(key='Mavuika', carry=True), dict(key='Citlali')], settings=dict(fight='own', level=95))),
    'newer account, artifact advice within limits': ('newer', 'advice', dict(members=[dict(key='Mavuika', carry=True), dict(key='Bennett')], limits=dict(chars=dict(Mavuika=dict(cr=40))), settings=dict(fight='general'))),
    'newer account, pieces to use up': ('newer', 'clean', {}),
    'small account, pieces to use up': ('small', 'clean', {}),
    'small account, a character to pull': ('small', 'pull', dict(char='Nicole', members=[dict(key='Diluc', carry=True), dict(key='Xingqiu'), dict(key='Bennett'), dict(key='Sucrose')], settings=dict(fight='general'))),
    'small account, a weapon to pull': ('small', 'pull', dict(weapon='WolfsGravestone', refine=2, members=[dict(key='Diluc', carry=True), dict(key='Xingqiu'), dict(key='Bennett'), dict(key='Sucrose')], settings=dict(fight='general'))),
    'small account, a team around a new character': ('small', 'pull', dict(char='Mualani', mode='new', minLevel=60, settings=dict(fight='general'))),
    'small account, two teams': ('small', 'several', lambda s: dict(count=2, carries=s.state()['roster']['order'][:2], minLevel=s.state()['roster']['minLevel'], settings=dict(fight='general'))),
    'newer characters, four teams': ('newer', 'several', lambda s: dict(count=4, carries=s.state()['roster']['order'][:5], goal='total', weapons=True, minLevel=s.state()['roster']['minLevel'], settings=dict(fight='general'))),
    'newer characters, two teams with build limits': ('newer', 'several', lambda s: dict(count=2, carries=s.state()['roster']['order'][:2], goal='weakest', limits=limited(s)['limits'], minLevel=s.state()['roster']['minLevel'], settings=dict(fight='general'))),
    'small account, two teams with nobody chosen': ('small', 'several', lambda s: dict(count=2, minLevel=s.state()['roster']['minLevel'], settings=dict(fight='general'))),
    'newer characters, three teams with one chosen': ('newer', 'several', lambda s: dict(count=3, carries=s.state()['roster']['order'][3:4], goal='weakest', minLevel=s.state()['roster']['minLevel'], settings=dict(fight='general'))),
    'small account, three teams with nobody chosen': ('small', 'split', lambda s: plan(s, carries=[])),
    'newer characters, three teams with one chosen for the bosses': ('newer', 'split', lambda s: plan(s, carries=s.state()['roster']['picks'][2:3])),
    'newer characters, best team with nobody chosen': ('newer', 'suggest', lambda s: dict(must=['Bennett'], minLevel=s.state()['roster']['minLevel'], top=3)),
    'odd export, find teammates': ('odd', 'suggest', dict(carry='Ganyu', minLevel=80, top=3)),
    'odd export, compare': ('odd', 'compare', dict(teams=[dict(name='A', gear='best', members=[dict(key='Ganyu', carry=True), dict(key='Mona'), dict(key='Venti'), dict(key='Diona')]),
                                                          dict(name='B', gear='equipped', members=[dict(key='Keqing', carry=True), dict(key='Fischl')])])),
}
MUST_FAIL = {
    'more teams than characters': ('small', 'several', lambda s: dict(count=4, carries=s.state()['roster']['order'][:4], minLevel=89)),
    'too many on-field characters': ('newer', 'several', lambda s: dict(count=3, carries=list(s.roster.chars)[:7])),
    'a new weapon nobody in the team can use': ('small', 'pull', dict(weapon='AquaSimulacra', members=[dict(key='Diluc', carry=True), dict(key='Bennett')])),
    'a new character who cannot stay on the field': ('small', 'pull', dict(char='Nicole', mode='new')),
    'no team for the energy check': ('small', 'energy', dict(members=[])),
    'no team for artifact advice': ('small', 'advice', dict(members=[])),
    'nothing chosen to pull': ('small', 'pull', dict(members=[dict(key='Diluc', carry=True)])),
    'a rotation that cannot be read': ('small', 'split', lambda s: plan(s, limits=dict(chars={s.state()['roster']['picks'][0]: dict(play=dict(field='E | Zz9'))}))),
    'a playstyle that does not exist': ('small', 'split', lambda s: plan(s, limits=dict(chars={s.state()['roster']['picks'][0]: dict(play=dict(field='#99'))}))),
    'an impossible Energy Recharge': ('small', 'split', lambda s: plan(s, limits=dict(chars={s.state()['roster']['picks'][0]: dict(er=390)}))),
}


def rules(s, p, teams):
    """What must be true of every plan for three teams, whatever the numbers say."""
    r, bad, pieces, arms, who = s.roster, [], [], [], []
    L, never = (p.get('limits') or {}).get('chars', {}), set((p.get('limits') or {}).get('never', []))
    owner = {a: k for k, x in L.items() for a in x.get('locks', [])}
    for t in teams:
        worn = [x for x in (four(r, [a['id'] for a in c['artifacts']]) for c in t['chars']) if x in TEAM_SETS]
        if len(worn) != len(set(worn)):
            bad.append('the same team set twice in one team')
        if len(t['chars']) > 4 or sum(c['carry'] for c in t['chars']) != 1:
            bad.append('a team without exactly one on-field character, or with more than four')
        for c in t['chars']:
            ids, x = [a['id'] for a in c['artifacts']], L.get(c['key'], {})
            who.append(c['key'])
            pieces += ids
            arms += [c['weapon']['id']] if c['weapon'] else []
            if len({a['slot'] for a in c['artifacts']}) != len(ids):
                bad.append(f"{c['name']} wears two pieces in one slot")
            if c['stats']['enerRech_'] * 100 < x.get('er', 0) - .01 or c['stats']['critRate_'] * 100 < x.get('cr', 0) - .01:
                bad.append(f"{c['name']} is below the minimum")
            if set(x.get('locks', [])) - set(ids):
                bad.append(f"{c['name']} does not wear the locked piece")
            if set(ids) & never or any(owner.get(a, c['key']) != c['key'] for a in ids):
                bad.append(f"{c['name']} wears a forbidden piece")
            if any(a['main'] not in x['mains'][a['slot']] for a in c['artifacts'] if a['slot'] in x.get('mains', {})):
                bad.append(f"{c['name']} has a main stat that is not allowed")
            if c['carry'] and x.get('play', {}).get('field') and c['rotation'] != x['play']['field']:
                bad.append(f"{c['name']} does not use the chosen rotation")
    for what, xs in (('character', who), ('artifact', pieces), ('weapon', arms)):
        if len(xs) != len(set(xs)):
            bad.append(f'one {what} is used twice')
    return bad


def one(name):
    acc, kind, p = {**CASES, **MUST_FAIL}[name]
    s, p, j, changed = play(acc, kind, p)
    bad = ['the roster was changed'] if changed else []
    if name in MUST_FAIL:
        if not j['error'] or 'went wrong' in j['error']:
            bad.append(f"expected a clear message, got: {j['error']}")
        return name, None, bad, ''
    if j['error']:
        return name, None, bad + [j['error']], ''
    teams = j['result']['teams']
    if kind in ('split', 'build', 'upgrade', 'several', 'advice', 'energy'):
        bad += rules(s, p, teams)
    if kind == 'pull':      # options, so each has to be right on its own
        bad += [x for t in teams + [j['result']['now']] if t for x in rules(s, p, [t])]
    if kind == 'build' and p.get('worn', True):
        bad += [f"{c['name']} should keep what they wear" for c in teams[0]['chars'] if c['key'] != p['key'] and len(s.roster.equipped(c['key'])) == 5 and {a['id'] for a in c['artifacts']} != set(s.roster.equipped(c['key']))]
    if kind == 'several' and len(teams) != p['count']:
        bad.append(f"{len(teams)} teams instead of {p['count']}")
    if kind in ('split', 'several') and len(p.get('carries') or []) < len(teams) and not set(p.get('carries') or []) <= {c['key'] for t in teams for c in t['chars'] if c['carry']}:
        bad.append('a chosen on-field character is not on the field')
    if kind == 'split':
        if len(teams) != 3:
            bad.append(f'{len(teams)} teams instead of 3')
    got = [dict(name=t['name'], chars=[dict(key=c['key'], carry=c['carry'], rotation=c['rotation'], weapon=c['weapon'] and c['weapon']['name'], artifacts=sorted(str(a['id']) for a in c['artifacts'])) for c in t['chars']]) for t in teams]
    if kind == 'advice':
        x, team = j['result'], {c['key'] for c in teams[0]['chars']}
        for y in x['level']:
            a = s.roster.every[y['piece']['id']]
            if a.level >= 20 or y['key'] not in team or not 0 < y['chance'] <= 1:
                bad.append(f"levelling {a.set} {a.slot} makes no sense")
        if len({y['piece']['id'] for y in x['level']}) != len(x['level']) or any(d['week'] > d['month'] * 1.2 for d in x['domains']):
            bad.append('the advice contradicts itself')
        got.append(dict(name='Level ' + ', '.join(str(y['piece']['id']) for y in x['level']) + '. Farm ' + ', '.join(d['name'] for d in x['domains']), chars=[]))
    if kind == 'energy':
        x = j['result']
        for y in x['energy']:
            if y['verdict'] in ('more', 'less') and not (y['gain'] >= .02 and (y['want'] > y['now']) == (y['verdict'] == 'more')) or y.get('low', 0) > y['now'] + .001:
                bad.append(f"the Energy Recharge advice for {y['name']} contradicts itself")
        if {y['key'] for y in x['energy']} != {c['key'] for c in teams[0]['chars']} or sorted(x['order']) != sorted(y['key'] for y in x['energy']) or not x['acts']:
            bad.append('the energy check misses a character')
        got.append(dict(name=', '.join(f"{y['key']} {y['verdict']} {y.get('want', '')}" for y in x['energy']), chars=[]))
    if kind == 'clean':
        go = [a['id'] for a in j['result']['go']]
        if any(s.roster.every[i].location for i in go):
            bad.append('a worn piece is called useless')
        got.append(dict(name='Use up ' + ', '.join(map(str, go)), chars=[]))
    return name, got, bad, s.fake.asked.hexdigest()[:16]


def difference(old, new):
    if len(old) != len(new):
        return f'{len(old)} teams became {len(new)}'
    for a, b in zip(old, new):
        x, y = [c['key'] for c in a['chars']], [c['key'] for c in b['chars']]
        if a['name'] != b['name'] or x != y:
            return f"{a['name']}: {', '.join(x)} became {b['name']}: {', '.join(y)}"
        for c, d in zip(a['chars'], b['chars']):
            for f in c:
                if c[f] != d[f]:
                    return f"{a['name']}, {c['key']}: other artifacts" if f == 'artifacts' else f"{a['name']}, {c['key']}: {f} {c[f]} became {d[f]}"


def main():
    try:
        want = json.load(open(os.path.join(HERE, 'expected.json'), encoding='utf-8'))
    except OSError:
        want = {}
    got, fails, broken = {}, 0, False
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        for name, plans, bad, asked in pool.map(one, [*CASES, *MUST_FAIL]):
            broken = broken or bool(bad)
            if plans is not None:
                got[name] = dict(search=asked, teams=plans)
                if name not in want:
                    bad.append('no expected plan yet. Run tests/run.py --accept')
                elif want[name]['teams'] != plans:
                    bad.append(f'the plan changed. First difference: {difference(want[name]['teams'], plans)}. If you meant that, run tests/run.py --accept')
            fails += bool(bad)
            note = not bad and plans is not None and want[name]['search'] != asked
            print(('ok    ' if not bad else 'WRONG ') + name + (' (note: the search went differently but ended with the same plan)' if note else '') + ''.join('\n        ' + x for x in dict.fromkeys(bad)), flush=True)
    if os.environ.get('NEW_PLANS') and len(got) == len(CASES) and not broken:       # never accept a plan that breaks a rule
        with open(os.environ['NEW_PLANS'], 'w', encoding='utf-8', newline='\n') as f:
            json.dump(got, f, indent=1, ensure_ascii=False)
            f.write('\n')
    return bool(fails)


if __name__ == '__main__':
    sys.exit(main())
