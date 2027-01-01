"""What both versions of the app share: roster state and the four kinds of job."""
import copy, itertools, json, os, time, traceback, uuid
from . import artifacts, build, energy, profiles
from .optimizer import BENCH, TRUST, Optimizer, Stopped, UserError, load_bosses, load_clears
from .roster import GAME, HERE, Roster

ELEMENTS = ('pyro', 'hydro', 'cryo', 'electro', 'anemo', 'geo', 'dendro', 'physical')
ROSTER = os.path.join(HERE, 'data', 'roster.json')


class Service:
    def __init__(self):
        self.roster, self.jobs = None, {}

    def engine(self, shatter):
        raise NotImplementedError

    def state(self):
        r = self.roster
        base = dict(sets={k: v['name'] for k, v in GAME['sets'].items() if v['sim']}, bosses=load_bosses())
        if not r:
            return dict(base, roster=None)
        chars, mates = [], self.line_ups()
        for k, c in r.chars.items():
            g, p = GAME['chars'][k], build.PROFILES.get(k)
            chars.append(dict(key=k, name=g['name'], ele=g['ele'], type=g['weapon'], rarity=g['rarity'], level=c['level'], cons=c['cons'], sim=bool(g['sim']),
                              estimate=g['unofficial'], carry=bool(p and p['carry']), support=bool(p and p['support']), sustain=bool(p and p['sustain']),
                              trust=TRUST.get(k, ['unchecked', ''])[0], trustNote=TRUST.get(k, ['', ''])[1],
                              rotCarry=p and p['carry'], rotSupport=p and p['support'], talent={t: c['talent'].get(t, 1) for t in ('auto', 'skill', 'burst')},
                              styles={w: [n for n, _ in v] for w, v in profiles.playstyles(k, p).items()} if p else dict(field=[], off=[]), sets=p['sets'] if p else [], usual=mates.get(k), weapon=c['weapon'], equipped=len(r.equipped(k)),
                              weapons=[dict(id=w['id'], label=f"{GAME['weapons'][w['key']]['name']} R{w.get('refinement', 1)}, level {w.get('level', 1)}") for w in r.usable_weapons(k, 1)]))
        return dict(base, pulls=self.pulls(), roster=dict(chars=sorted(chars, key=lambda c: (-c['level'], -c['rarity'], c['name'])), artifacts=len(r.artifacts), total=r.total_artifacts, weapons=len(r.weapons), unknown=r.unknown, pieces=[a.show() for a in r.artifacts.values()], artifactLevel=r.artifact_level, **self.suggestions()))

    def pulls(self):
        """What this account could still get: characters and weapons it does not own."""
        own, arms = self.roster.chars, {w['key'] for w in self.roster.weapons}
        return dict(chars=[dict(key=k, name=g['name'], ele=g['ele'], type=g['weapon'], rarity=g['rarity'], carry=bool(build.PROFILES[k]['carry']), support=bool(build.PROFILES[k]['support']),
                                sustain=bool(build.PROFILES[k]['sustain']), sim=True, trust=TRUST.get(k, ['unchecked'])[0], trustNote=TRUST.get(k, ['', ''])[1])
                           for k, g in GAME['chars'].items() if g['sim'] and k not in own and not k.startswith('Traveler')],
                    weapons=[dict(key=k, name=w['name'], type=w['type'], rarity=w['rarity']) for k, w in sorted(GAME['weapons'].items(), key=lambda x: (-x[1]['rarity'], x[1]['name'])) if w['sim'] and k not in arms and w['rarity'] >= 4])

    def borrow(self, char=None, weapon=None, cons=0, talent=9, refine=1):
        """This account with one more character, weapon or both. Returns (roster, id of the new weapon)."""
        r, i = copy.copy(self.roster), None
        if weapon:
            if weapon not in GAME['weapons'] or not GAME['weapons'][weapon]['sim']:
                raise UserError('This weapon has no simulator model yet.')
            i = max([w['id'] for w in r.weapons], default=-1) + 1
            r.weapons = [*r.weapons, dict(key=weapon, level=90, ascension=6, refinement=refine, location='', id=i)]
        if char:
            if char not in GAME['chars'] or not GAME['chars'][char]['sim']:
                raise UserError('This character has no simulator model yet.')
            r.chars = {**r.chars, char: dict(key=char, level=90, cap=90, cons=cons, talent=dict(auto=talent, skill=talent, burst=talent), weapon=i)}
        return r, i

    def known(self, r=None):
        """Recorded teams this account can field: [(times recorded, [on-field character, others])]."""
        r, seen = r or self.roster, {}
        for t in [[x['key'] for x in c['team']] for rows in load_clears()['bosses'].values() for c in rows] + [b['team'] for b in BENCH['runs']]:
            if len(t) == 4 and all(k in r.chars and GAME['chars'][k]['sim'] for k in t):
                lead = next((k for k in ('Anastasya', 'Sandrone', *t) if k in t and build.PROFILES[k]['carry']), t[0])
                n, _ = seen.get(frozenset(t), (0, 0))
                seen[frozenset(t)] = (n + 1, [lead] + [k for k in t if k != lead])
        return list(seen.values())

    def line_ups(self):
        """For each character, one of the recorded teams they are in: {key: [on-field character, others]}."""
        r, out = self.roster, {}
        for n, t in self.known():
            for k in t:
                rank = (t[0] == k, min(r.chars[x]['level'] for x in t) >= 70, n, t)
                out[k] = max(out.get(k, rank), rank)
        return {k: v[3] for k, v in out.items()}

    def suggestions(self):
        """Starting choices that fit this account: who to put on the field, example teams, and the lowest level to use."""
        r = self.roster
        ready = lambda lv: [k for k, c in r.chars.items() if c['level'] >= lv and GAME['chars'][k]['sim']]
        level = next((lv for lv in (80, 70, 60, 50, 40, 20) if len(ready(lv)) >= 16), 1)
        clears = [[x['key'] for x in c['team']] for rows in load_clears()['bosses'].values() for c in rows]
        season = {t[0] for t in clears}
        worth = {}
        for k in ready(level):
            c, g, p = r.chars[k], GAME['chars'][k], build.PROFILES[k]
            if not p['carry']:
                continue
            w = r.weapon_by_id(c['weapon']) if c['weapon'] is not None else None
            t = [c['talent'].get(x, 1) for x in ('auto', 'skill', 'burst')]
            gear = sum(r.artifacts[i].level for i in r.equipped(k)) / 100
            v = (c['level'] / 90) ** 2 * (1 + sum(t) / 30) * (1 + .2 * gear) * (1.25 if g['rarity'] == 5 else 1) * (1 + .06 * min(c['cons'], 6 if g['rarity'] == 5 else 2))
            v *= {5: 1.15, 4: 1}.get(GAME['weapons'][w['key']]['rarity'], .8) if w else .7
            trust = TRUST.get(k, ['unchecked'])[0]
            v *= (1.3 if k in season else 1) * (.5 if p['support'] and trust != 'checked' else 1)      # better kept as a teammate
            worth[k] = v * {'checked': 1.25, 'rough': 1.15, 'low': .75}.get(trust, 1)
        picks = sorted(worth, key=lambda k: -worth[k])
        picks = [k for i, k in enumerate(picks) if not (k.startswith('Traveler') and any(x.startswith('Traveler') for x in picks[:i]))][:8]
        order, picks = picks, picks[:3]
        starters = []
        for k in picks:
            team = next((t for t in clears if t[0] == k and all(x in r.chars and GAME['chars'][x]['sim'] for x in t)), [k])
            starters.append(dict(name=GAME['chars'][k]['name'], members=team))
        return dict(picks=picks, order=order, starters=starters, minLevel=level)

    # ----- jobs
    def start(self, kind, p):
        if kind not in ('compare', 'suggest', 'split', 'build', 'upgrade', 'pull', 'several', 'advice', 'clean', 'energy'):
            raise UserError('Unknown job')
        if not self.roster:
            raise UserError('Load your roster first.')
        self.stop()
        i = uuid.uuid4().hex
        self.jobs[i] = dict(text='Starting', progress=0, result=None, error=None, stop=False, done=False)
        return i

    def job(self, i):
        j = self.jobs.get(i)
        return {k: j.get(k) for k in ('text', 'progress', 'result', 'error', 'done')} if j else {'error': 'Unknown job', 'done': True}

    def stop(self):
        for j in self.jobs.values():
            j['stop'] = True

    def proven(self):
        return Optimizer(self.roster, None).proven()

    async def work(self, i, kind, p):
        job = self.jobs[i]
        t0 = time.time()
        try:
            s = p.get('settings', {})
            st = build.Settings(ping=clamp(s.get('ping', 80), 0, 500), level=int(clamp(s.get('level', 100), 1, 120)), resist=clamp(s.get('resist', .1), -1, 3), res={k: clamp(v, -1, 5) for k, v in (s.get('res') or {}).items() if k in ELEMENTS},
                                duration=clamp(s.get('duration', 100), 20, 300), targets=int(clamp(s.get('targets', 1), 1, 5)), quests=bool(s.get('quests', True)),
                                energy=bool(s.get('particles', True)), start=None if s.get('fullEnergy') else 0, off=[k for k in s.get('noSets') or [] if k in GAME['sets']])
            self.stygian = s.get('fight', 'stygian') == 'stygian'      # boss times are only worth simulating when that is the fight
            def say(text, f):
                job['text'], job['progress'] = text, max(job['progress'], round(f, 3))
            eng = self.engine(bool(s.get('shatter')))
            n0 = eng.sims
            o = Optimizer(self.roster, eng, st, say, lambda: job['stop'], *self.limits(p.get('limits') or {}))
            job['result'] = await getattr(self, 'do_' + kind)(o, p)
            job['result'].update(seconds=round(time.time() - t0, 1), sims=eng.sims - n0)
        except Stopped:
            job['error'] = 'Stopped.'
        except (UserError, ValueError, RuntimeError) as e:
            job['error'] = str(e)
        except Exception:
            traceback.print_exc()
            job['error'] = 'Something went wrong. If it keeps happening, reload the page.'
        job['done'] = True

    @staticmethod
    def what_if(x):
        top = dict(level=(1, 100), cons=(0, 6), auto=(1, 10), skill=(1, 10), burst=(1, 10))
        return {k: int(clamp(v, *top[k])) for k, v in (x or {}).items() if k in top and v is not None}

    @staticmethod
    def rotation(key, where, r):
        """'#1' is the second built-in playstyle; anything else is shorthand typed by the player."""
        name = GAME['chars'][key]['name']
        if r.startswith('#'):
            ways = profiles.playstyles(key, build.PROFILES[key])[where] if key in build.PROFILES else []
            if not r[1:].isdigit() or int(r[1:]) >= len(ways):
                raise UserError(f'The playstyle chosen for {name} does not exist any more. Choose another under Build limits.')
            return ways[int(r[1:])][1]
        try:
            if not profiles.to_gcsl('x', r.split('>>', 1)[-1]).strip():
                raise ValueError('It has no steps.')
            profiles.to_gcsl('x', r.split('>>', 1)[0])
        except ValueError as e:
            raise UserError(f'The rotation for {name} cannot be read: {e}')
        return r

    def limits(self, x):
        """Checks the player's build limits. Returns ({character: limit}, [artifacts nobody may use])."""
        r, out, owner, armed = self.roster, {}, {}, {}
        for k, v in (x.get('chars') or {}).items():
            if k not in r.chars:
                continue
            name, y = GAME['chars'][k]['name'], {}
            for stat in ('er', 'cr'):
                if v.get(stat):
                    y[stat] = clamp(v[stat], 0, 400 if stat == 'er' else 100)
            y['sets'] = [s for s in v.get('sets') or [] if GAME['sets'].get(s, {}).get('sim')]
            y['mains'] = {s: list(m) for s, m in (v.get('mains') or {}).items() if s in ('sands', 'goblet', 'circlet') and m}
            y['locks'] = {}
            for i in v.get('locks') or []:
                a = r.artifacts.get(i)
                if not a:
                    raise UserError(f'An artifact locked to {name} is not in this roster any more. Remove it under Build limits.')
                if i in owner:
                    raise UserError(f"The same {a.slot} is locked to {owner[i]} and {name}. Remove one of the locks under Build limits.")
                owner[i] = name
                y['locks'][a.slot] = i
            if v.get('weapon') is not None:
                if not any(w['id'] == v['weapon'] for w in r.usable_weapons(k, 1)):
                    raise UserError(f'The weapon locked to {name} is not in this roster any more. Choose another under Build limits.')
                if v['weapon'] in armed:
                    raise UserError(f"The same weapon is locked to {armed[v['weapon']]} and {name}. Remove one of the locks under Build limits.")
                armed[v['weapon']] = name
                y['weapon'] = v['weapon']
            y['asif'] = self.what_if(v.get('asif'))
            y['play'] = {w: self.rotation(k, w, r) for w, r in (v.get('play') or {}).items() if w in ('field', 'off') and r}
            y = {a: b for a, b in y.items() if b or b == 0}
            if y:
                out[k] = y
        return out, [i for i in x.get('never') or [] if i in r.artifacts and i not in owner]

    async def do_compare(self, o, p):
        out, used, usedw, n = [], set(), set(), len(p['teams'])
        for i, t in enumerate(p['teams']):
            spec = []
            for m in t['members']:
                m = dict(m, asif=self.what_if(m.get('asif')))
                if t.get('gear') == 'equipped':
                    m['artifacts'] = self.roster.equipped(m['key'])
                spec.append(m)
            if len(spec) < 1:
                raise UserError(f"{t['name']} has no characters.")
            if t.get('gear') == 'equipped':
                o.say(f"{t['name']}: simulating", i / n)
                ms = o.members(spec)
                r = await o.report(ms, 500)
            else:
                r = await o.optimise(spec, used if p.get('share') is False else (), usedw if p.get('share') is False else (), bool(p.get('weapons')), i / n, (i + 1) / n, f"{t['name']}: ")
                for c in r['chars']:
                    used |= {a['id'] for a in c['artifacts']}
                usedw |= set(r['usedWeapons'])
            r['name'], r['bossCheck'] = t['name'], await o.bosses(r['spec']) if self.stygian else None
            out.append(r)
        return dict(teams=out)

    async def do_suggest(self, o, p):
        r = await o.suggest(p['carry'], p.get('must', []), p.get('exclude', []), int(p.get('minLevel', 80)), bool(p.get('sustain', True)), int(clamp(p.get('top', 5), 1, 10)), bool(p.get('weapons')),
                            [t[1:] for _, t in self.known() if t[0] == p['carry']])
        for i, t in enumerate(r['teams']):
            t['name'], t['bossCheck'] = f'Option {i + 1}', await o.bosses(t['spec']) if self.stygian else None
        return r

    async def do_build(self, o, p):
        spec = [dict(m, asif=self.what_if(m.get('asif'))) for m in p['members']]
        if p.get('key') not in {m['key'] for m in spec}:
            raise UserError('Choose a character first.')
        r = await o.best_build(spec, p['key'], bool(p.get('worn', True)))
        t = r['teams'][0]
        t['name'], t['bossCheck'] = 'Team with ' + GAME['chars'][p['key']]['name'], await o.bosses(t['spec']) if self.stygian else None
        return r

    async def do_upgrade(self, o, p):
        spec = [dict(m, asif=self.what_if(m.get('asif'))) for m in p['members']]
        if not spec:
            raise UserError('Choose a team first.')
        r = await o.upgrades(spec, bool(p.get('swap', True)))
        r['teams'][0]['name'], r['teams'][0]['bossCheck'] = 'Your team now', None
        return r

    async def do_advice(self, o, p):
        spec = [dict(m, asif=self.what_if(m.get('asif'))) for m in p.get('members') or []]
        if not spec:
            raise UserError('Choose a team first.')
        r = await artifacts.advise(o, spec)
        r['teams'][0]['name'], r['teams'][0]['bossCheck'] = 'Your team with the best pieces you have at level', None
        return r

    async def do_energy(self, o, p):
        spec = [dict(m, asif=self.what_if(m.get('asif'))) for m in p.get('members') or []]
        if not spec:
            raise UserError('Choose a team first.')
        r = await energy.helper(o, spec)
        r['teams'][0]['name'], r['teams'][0]['bossCheck'] = 'Your team now', None
        return r

    async def do_clean(self, o, p):
        o.say('Comparing every piece with what your characters need', .3)
        return dict(teams=[], **artifacts.clean(self.roster, o.limits, o.never))

    async def do_pull(self, o, p):
        """A character or weapon the player does not own, tried in one of their teams. Both sides get the best artifacts the
        player has, or the newcomer would win only because their gear was chosen and the team's was not."""
        char, weapon, name = p.get('char') or None, p.get('weapon') or None, lambda k: GAME['chars'][k]['name']
        if not char and not weapon:
            raise UserError('Choose a character or weapon first.')
        r, wid = self.borrow(char, weapon, int(clamp(p.get('cons', 0), 0, 6)), int(clamp(p.get('talent', 9), 1, 10)), int(clamp(p.get('refine', 1), 1, 5)))
        new = Optimizer(r, o.e, o.st, o.say, o.stop, o.limits, o.never)
        team = [m for m in p.get('members') or [] if m['key'] in self.roster.chars]
        if char and p.get('mode') == 'new':
            if not build.PROFILES[char]['carry']:
                raise UserError(f'{name(char)} only plays as a support here. Add them to one of your teams instead.')
            x = await new.suggest(char, top=3, min_level=int(p.get('minLevel', 80)), known=[t[1:] for _, t in self.known(r) if t[0] == char])
            for n, t in enumerate(x['teams']):
                t['name'], t['bossCheck'] = f'Option {n + 1}', None
                for c in t['chars']:
                    if c['weapon'] and c['weapon']['id'] == wid:
                        c['weapon']['new'] = True
            return dict(x, now=None)
        if not team:
            raise UserError('Choose one of your teams first.')
        team = [dict({k: v for k, v in m.items() if k in ('key', 'carry', 'rotation', 'sets')}, asif=self.what_if(m.get('asif')), weapon=m.get('weapon') if m.get('weapon') is not None else self.roster.chars[m['key']]['weapon']) for m in team]
        if not any(m.get('carry') for m in team):
            team[0]['carry'] = True
        tries = []
        if char:
            can = build.PROFILES[char]
            tries = [[dict(key=char, carry=True, weapon=wid) if x is m and m.get('carry') else dict(key=char, weapon=wid) if x is m else x for x in team] for m in team if (can['carry'] if m.get('carry') else can['support'])]
            if len(team) < 4 and can['support']:
                tries.append([*team, dict(key=char, weapon=wid)])
            if len(tries) > 2:       # a quick look at who should make room, then the best two properly
                cfgs, at = [], []
                for n, t in enumerate(tries):
                    sup, car = [new.quick_build(m['key'], False) for m in t if not m.get('carry')], next(new.quick_build(m['key'], True) for m in t if m.get('carry'))
                    for perm in itertools.permutations(sup):
                        cfgs.append(build.config([*perm, car], new.st, 40))
                        at.append(n)
                top = {}
                for n, x in zip(at, await new.sims(cfgs, 'Looking who should make room', 0, .1)):
                    top[n] = max(top.get(n, 0), 0 if x.get('err') else x['dps'])
                tries = [tries[n] for n in sorted(top, key=lambda n: -top[n])[:2]]
        else:
            tries = [m['key'] for m in team if GAME['chars'][m['key']]['weapon'] == GAME['weapons'][weapon]['type']]
            # what counts is the gain over the best weapon they own, not over whatever they happen to hold
            team = [{k: v for k, v in m.items() if k != 'weapon'} if m['key'] in tries else m for m in team]
        if not tries:
            raise UserError(f"Nobody in this team can use a {GAME['weapons'][weapon]['type']}." if weapon and not char else f'{name(char)} does not fit this team.')
        part = .9 / (len(tries) + 1)
        now = await o.optimise(team, weapons=not char, lo=.1, hi=.1 + part, label='Your team now: ')
        now['name'], now['bossCheck'], out = 'Your team now, with your best artifacts' + ('' if char else ' and weapons'), None, []
        if not char:
            have = {c['key']: c['weapon'] and c['weapon']['id'] for c in now['chars']}
            team = [dict(m, weapon=have[m['key']]) for m in team]
            tries = [[dict(x, weapon=wid) if x['key'] == k else x for x in team] for k in tries]
        for n, t in enumerate(tries):
            x = await new.optimise(t, weapons=bool(char) and not weapon, lo=.1 + part * (n + 1), hi=.1 + part * (n + 2), label=f'Try {n + 1} of {len(tries)}: ')
            gone = next((m['key'] for m in team if m['key'] not in {y['key'] for y in t}), None)
            user = next((a['key'] for a, b in zip(t, team) if not char and a['weapon'] != b['weapon']), None)
            x.update(name=f"{name(char)} instead of {name(gone)}" if gone else f'{name(char)} added' if char else f"{GAME['weapons'][weapon]['name']} on {name(user)}", bossCheck=None, gain=x['dps'] / now['dps'] - 1, unsafe=now['sustain'] and not x['sustain'])
            for c in x['chars']:
                if c['weapon'] and c['weapon']['id'] == wid:
                    c['weapon']['new'] = True
            out.append(x)
        out.sort(key=lambda x: -x['dps'])
        return dict(teams=out, now=now)

    async def do_several(self, o, p):
        r = await o.several([k for k in p.get('carries') or [] if k in self.roster.chars], int(clamp(p.get('count', 2), 1, 4)), p.get('exclude', []), int(p.get('minLevel', 80)),
                            bool(p.get('sustain', True)), p.get('goal', 'even'), bool(p.get('weapons')), [t for _, t in self.known()])
        for i, t in enumerate(r['teams']):
            t['name'], t['bossCheck'] = f"Team {i + 1}, {next(c['name'] for c in t['chars'] if c['carry'])}", None
        return r

    async def do_split(self, o, p):
        if p.get('mode') == 'proven':
            r = await o.proven_split(p.get('exclude', []), bool(p.get('weapons')))
        else:
            r = await o.split(p['carries'], p.get('exclude', []), int(p.get('minLevel', 80)), bool(p.get('sustain', True)), p.get('goal', 'weakest'), bool(p.get('weapons')))
        for t in r['teams']:
            t['name'], t['bossCheck'] = t['boss']['name'], [t['boss']]
        return r


def clamp(v, a, b):
    return max(a, min(b, float(v)))


def read(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def write(p, d):
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f)
    os.replace(p + '.tmp', p)


