"""Team-level work: optimise a team, suggest teammates, split a roster into three teams, check bosses."""
import copy, heapq, itertools, json, math, os, re
from . import profiles
from .average import average
from .build import PROFILES, TEAM_SETS, Member, Settings, Scorer, allowed_mains, as_if, candidates, changes, config, describe, meets, sheet, styles, why_not
from .profiles import split_parts
from .roster import GAME, HERE, SLOTS

STELLAR = {'Anastasya', 'Danica', 'Sandrone', 'Odette', 'YaeMiko', 'Alyosha', 'Qiqi', 'Diona'}


BENCH = json.load(open(os.path.join(HERE, 'data', 'benchmarks.json'), encoding='utf-8'))
CARRY = BENCH['carry_factor']       # carries that real runs show the simulator undervalues
TRUST = BENCH['trust']              # how well each on-field character's numbers match real boss clears


# Nobody plays with perfect timing, so every result is the mean of three fights: on time, a little slow and slower,
# each with a different length. A build that only works when every burst lines up exactly does not win.
TIMINGS = ((0, 1.1), (5, 1.0), (11, 1.2))       # extra frames per swap, skill and burst; fight length


def timings(cfg):
    it = int(re.search(r'iteration=(\d+)', cfg).group(1))
    out = []
    for late, length in TIMINGS:
        c = re.sub(r'iteration=\d+', f'iteration={math.ceil(it / 3)}', cfg, count=1)
        c = re.sub(r'(swap|skill|burst)_delay=(\d+)', lambda m: f'{m[1]}_delay={int(m[2]) + late}', c, count=3)
        out.append(re.sub(r'duration=(\d+)', lambda m: f'duration={round(int(m[1]) * length)}', c, count=1))
    return out


MORA = (12500, 17500, 25000, 30000, 37500, 120000, 260000, 450000, 700000)      # one talent from level 1 to 2, 2 to 3, ...
WEEKLY = (0, 0, 0, 0, 0, 1, 1, 2, 2)      # weekly boss drops for the same steps


class Stopped(Exception):
    pass


class UserError(Exception):
    pass


class Limit(UserError):
    """A character's own build limits cannot be met."""


class Optimizer:
    def __init__(self, roster, engine, settings=None, say=None, stop=None, limits=None, never=()):
        self.real = roster.chars
        what_if = {k: as_if(roster.chars[k], x['asif']) for k, x in (limits or {}).items() if x.get('asif') and k in roster.chars}
        if what_if:
            roster = copy.copy(roster)
            roster.chars = {**roster.chars, **what_if}
        self.r, self.e, self.st = roster, engine, settings or Settings()
        self.say, self.stop = say or (lambda *a: None), stop or (lambda: False)
        self.quick = {}
        self.limits, self.never = limits or {}, set(never)       # per character: er, cr, sets, mains, weapon, locks; pieces nobody may use
        self.owner = {i: k for k, x in self.limits.items() for i in x.get('locks', {}).values()}
        self.weapon_owner = {x['weapon']: k for k, x in self.limits.items() if x.get('weapon') is not None}

    # ----- helpers
    async def sims(self, cfgs, text=None, lo=0, hi=1):
        parts = [x for c in cfgs for x in timings(c)]
        out = self.e.run(parts, (lambda d, n: self.say(text, lo + (hi - lo) * d / max(1, n))) if text else None, self.stop)
        if hasattr(out, '__await__'):       # the browser version runs simulations in web workers
            out = await out
        if self.stop():
            raise Stopped()
        n = len(TIMINGS)
        groups = [out[i * n:i * n + n] for i in range(len(cfgs))]
        return [next((r for r in g if r.get('err')), None) or dict(average(g), low=min(r['dps'] for r in g)) for g in groups]

    def make(self, k, weapon=None, artifacts=None, carry=False, sets=None, rotation=None, asif=None):
        x = self.limits.get(k, {})
        locked = weapon is not None or x.get('weapon') is not None
        if weapon is None:
            weapon = x.get('weapon')
        if weapon is None and self.weapon_owner:         # somebody else may have this character's weapon locked
            mine = [self.r.chars[k]['weapon']] + [w['id'] for w in self.r.usable_weapons(k, 1)]
            weapon = next((w for w in mine if w is not None and w not in self.weapon_owner), None)
        m = Member(self.r, k, weapon, artifacts, carry, sets or x.get('sets'), rotation or x.get('play', {}).get('field' if carry else 'off'))
        m.weapon_locked, m.rotation_locked = locked, bool(m.rotation)
        if asif:
            m.asif, m.c = asif, as_if(m.c, asif)
        m.limit = {a: b for a, b in x.items() if a in ('er', 'cr', 'mains', 'locks') and b}
        if m.sets:
            m.limit['sets'] = m.sets
        m.avoid = (self.never | set(self.owner)) - set(m.limit.get('locks', {}).values())
        return m

    def check(self, keys):
        """Stop early if somebody's limits cannot be met with everything this account has."""
        for k in dict.fromkeys(keys):
            if k in self.limits and k in self.r.chars and GAME['chars'][k]['sim']:
                self.quick_build(k, bool(PROFILES[k]['carry']) and not PROFILES[k]['support'])

    def members(self, spec):
        """spec: [{key, carry, weapon, artifacts, sets, rotation}]"""
        ms = []
        for s in spec:
            k = s['key']
            if k not in self.r.chars:
                raise UserError(f"{GAME['chars'].get(k, {}).get('name', k)} is not in your roster.")
            if not GAME['chars'][k]['sim']:
                raise UserError(f"{GAME['chars'][k]['name']} has no simulator model yet, so no DPS can be calculated.")
            m = self.make(k, s.get('weapon'), s.get('artifacts'), bool(s.get('carry')), s.get('sets'), s.get('rotation') or None, s.get('asif'))
            m.locked = bool(s.get('artifacts'))
            ms.append(m)
        if len({m.key for m in ms}) < len(ms) or sum(m.key.startswith('Traveler') for m in ms) > 1:
            raise UserError('The same character is in this team twice.')
        if ms and not any(m.carry for m in ms):
            m = next((m for m in ms if m.p['carry']), ms[-1])
            m.carry = True
            if not next(s for s in spec if s['key'] == m.key).get('rotation'):
                m.rotation = self.limits.get(m.key, {}).get('play', {}).get('field')
                m.rotation_locked = bool(m.rotation)
        return ms

    def quick_build(self, key, carry):
        if (key, carry) not in self.quick:
            m = self.make(key, carry=carry)
            c = candidates(m, er_steps=(10,))
            if m.limit and not c:
                raise Limit(why_not(m))
            want = m.p['sets']
            # prefer the character's usual sets, in order, unless the pieces are much worse
            best = max(c, key=lambda x: x[2] * (1.25 - .04 * want.index(s4) if (s4 := four(self.r, x[1])) in want else 1), default=None)
            m.artifacts = best[1] if best else []
            self.quick[key, carry] = m
        return self.quick[key, carry]

    def first_builds(self, ms, used, only_limited=False):
        """Sensible starting artifacts without simulating. Adds what it takes to used.
        Characters with limits choose first, in whichever order leaves enough for all of them."""
        order = sorted((m for m in ms if not m.locked and not m.artifacts), key=lambda m: (not m.carry, m.p['kind'] == '-'))
        strict, error = [m for m in order if m.limit], None
        for way in itertools.permutations(strict) if strict else ():
            taken = set(used)
            try:
                self.dress(ms, way, taken)
            except Limit as e:
                error = error or e
                for m in strict:
                    m.artifacts = []
                continue
            used |= taken
            break
        else:
            if error:
                raise error
        if not only_limited:
            self.dress(ms, [m for m in order if not m.limit], used)

    def dress(self, ms, order, used):
        for m in order:
            c = candidates(m, used, (10,), worn=self.worn(ms, m))
            c = [x for x in c if not self.clash(ms, m, x[1])] or c
            if m.limit and not c:
                raise Limit(why_not(m, used))
            want = m.sets or m.p['sets']
            if c:
                m.artifacts = max(c, key=lambda x: x[2] * (1.2 if four(self.r, x[1]) in want[:2] else 1.1 if four(self.r, x[1]) in want else 1))[1]
                used |= set(m.artifacts)

    def set_builds(self, m, used=()):
        """The best build per set, for the simulator to choose from."""
        out = {}
        for _, ids, _ in sorted(candidates(m, used, (10,)), key=lambda x: -x[2]):
            out.setdefault(four(self.r, ids), ids)
        return list(out.values())

    def carry_sets(self, m, used=()):
        """Builds to try on an on-field character. The quick score cannot tell which sets work in which team:
        Marechaussee Hunter, for example, does nothing unless HP keeps changing."""
        return self.set_builds(m, set(used) - set(m.artifacts))

    async def fit_carries(self, teams, text, lo, hi):
        """teams: [(members, builds for the on-field character, settings)]. Gives each its best build; returns the DPS."""
        cfgs, where = [], []
        for n, (ms, builds, st) in enumerate(teams):
            car = next(m for m in ms if m.carry)
            now = car.artifacts
            for ids in [now] + [b for b in builds if b != now]:
                car.artifacts = ids
                cfgs.append(config(ms, st, 9))
                where.append((n, ids))
            car.artifacts = now
        best = {}
        for (n, ids), x in zip(where, await self.sims(cfgs, text, lo, hi)):
            if not x.get('err') and x['dps'] > best.get(n, (0,))[0]:
                best[n] = (x['dps'], ids)
        for n, (_, ids) in best.items():
            next(m for m in teams[n][0] if m.carry).artifacts = list(ids)
        return [best.get(n, (0,))[0] for n in range(len(teams))]

    # ----- full optimisation of one team
    async def optimise(self, spec, used=(), used_weapons=(), weapons=False, lo=0.0, hi=1.0, label='', thorough=True):
        """thorough also tries bursts together with artifacts, and starts again from the worn gear. The three-team plan goes without:
        it takes half as long again there and the plans came out the same."""
        ms = self.members(spec)
        used, used_weapons = set(used), set(used_weapons)
        for m in ms:
            used |= set(m.artifacts)
        used_weapons |= {w for w, k in self.weapon_owner.items() if k not in {m.key for m in ms}}
        for m in sorted(ms, key=lambda m: not m.weapon_locked):      # a weapon can only be in one place
            if m.weapon and m.weapon['id'] in used_weapons:
                m.weapon = next((w for w in self.r.usable_weapons(m.key, 1) if w['id'] not in used_weapons), None)
            if m.weapon:
                used_weapons.add(m.weapon['id'])
        step = lambda f: lo + (hi - lo) * f
        self.first_builds(ms, used)
        self.say(label + 'Testing rotation order', step(.05))
        cur = await self.tune_rotation(ms)
        for rnd in range(2):
            by = sorted(ms, key=lambda m: -cur['dmg'].get(m.key, 0))
            for n, m in enumerate(by):
                f = .15 + .3 * rnd + .3 * n / len(by)
                if weapons and not m.weapon_locked and rnd == 0:
                    self.say(f"{label}Testing weapons on {m.g['name']}", step(f))
                    cur = await self.try_weapons(ms, m, used_weapons, cur)
                if m.locked:
                    continue
                self.say(f"{label}Testing artifact sets on {m.g['name']}", step(f))
                cur = await self.try_builds(ms, m, used, cur)
        self.say(label + 'Testing sets on two characters together', step(.74))
        cur = await self.try_pairs(ms, used, cur)
        if thorough:
            cur = await self.try_bursts(ms, used, cur)
        for n, m in enumerate(sorted(ms, key=lambda m: -cur['dmg'].get(m.key, 0))):
            if not m.locked:
                self.say(f"{label}Fine-tuning pieces on {m.g['name']}", step(.76 + .04 * n))
                cur = await self.swap_pieces(ms, m, used, cur, 2 if n < 2 else 1)
        self.say(label + 'Final rotation check', step(.9))
        await self.tune_rotation(ms)
        if thorough:
            self.say(label + 'Trying the gear they wear now', step(.92))
            used = await self.from_worn(ms, used)
        res = await self.report(ms, 400)
        for m in ms:
            if not m.locked and not meets(m, m.artifacts):
                raise Limit(why_not(m, used - set(m.artifacts)))
        res['usedWeapons'] = [m.weapon['id'] for m in ms if m.weapon]
        return res

    async def from_worn(self, ms, used):
        """The search above starts from nothing and can get stuck below what the player already wears, so this starts from
        the worn gear and improves that. Near-ties go to the worn gear: fewer pieces to move. Returns the used pieces."""
        def state():
            return list(ms), {m.key: (list(m.artifacts), m.rotation) for m in ms}

        def restore(s):
            ms[:] = s[0]
            for m in ms:
                m.artifacts, m.rotation = list(s[1][m.key][0]), s[1][m.key][1]
        mine = {i for m in ms if not m.locked for i in m.artifacts}
        others, found = used - mine, state()
        wear = {}
        for m in ms:
            on = [] if m.locked else self.r.equipped(m.key)
            if len({self.r.artifacts[i].slot for i in on}) == len(on) == 5 and not set(on) & (others | m.avoid) and meets(m, on):
                wear[m.key] = on
        if all(set(m.artifacts) == set(wear.get(m.key, m.artifacts)) for m in ms):
            return used
        for m in ms:
            if not m.locked:
                m.artifacts = list(wear.get(m.key, []))
        if any(self.clash(ms, m, m.artifacts) for m in ms if m.key in wear):
            restore(found)
            return used
        taken = others | {i for m in ms for i in m.artifacts}
        try:
            self.first_builds(ms, taken)
        except Limit:
            restore(found)
            return used
        await self.tune_rotation(ms)
        for m in list(ms):
            if not m.locked:
                await self.swap_pieces(ms, m, taken, None, 1)
        await self.tune_rotation(ms)
        worn = state()
        cfgs = [config(ms, self.st, 400)]
        restore(found)
        cfgs.append(config(ms, self.st, 400))
        a, b = await self.sims(cfgs)
        if a.get('err') or not b.get('err') and a['dps'] < b['dps'] * .997:
            return used
        restore(worn)
        return taken

    async def measure(self, ms, it):
        r = (await self.sims([config(ms, self.st, it)]))[0]
        if r.get('err'):
            raise UserError(clean(r['err']))
        return dict(dps=r['dps'], dmg={m.key: c['dps'] for m, c in zip(ms, r['chars'])})

    async def pick(self, ms, options, it, apply, margin=.004, recheck=0, longer=3, liking=lambda o: 1):
        """Simulate the options and apply the one with the highest team DPS. The first option is the current one and
        stays unless another clearly beats it. With recheck, the best few are simulated again for longer first."""
        async def test(opts, n):
            cfgs = []
            for o in opts:
                apply(o)
                cfgs.append(config(ms, self.st, n))
            return await self.sims(cfgs)
        rs = await test(options, it)
        for r, o in zip(rs, options):       # near-ties go to the usual, easier version
            r['worth'] = r['dps'] * liking(o)
        if recheck and len(options) > 2:
            top = sorted(range(1, len(rs)), key=lambda i: -rs[i]['worth'])[:recheck]
            options = [options[0]] + [options[i] for i in top]
            rs, margin = await test(options, it * longer), .0015
            for r, o in zip(rs, options):
                r['worth'] = r['dps'] * liking(o)
        best = max(range(len(rs)), key=lambda i: rs[i]['worth'] * (1 + margin if i == 0 else 1))
        apply(options[best])
        if rs[best].get('err'):
            raise UserError(clean(rs[best]['err']))
        return dict(dps=rs[best]['dps'], dmg={m.key: c['dps'] for m, c in zip(ms, rs[best]['chars'])})

    def worn(self, ms, me):
        return {four(self.r, m.artifacts) for m in ms if m is not me and m.artifacts}

    def clash(self, ms, me, ids):
        """Would these pieces repeat a team set a teammate already wears? Sets chosen by hand are left alone."""
        s = four(self.r, ids)
        return len(me.sets) != 1 and s in TEAM_SETS and s in self.worn(ms, me)

    def usual(self, m):
        """How much a near-tie leans towards a character's normal set."""
        want = m.p['sets']

        def liking(ids):
            s = four(self.r, ids)
            return 1.02 if want and s == want[0] else 1.01 if s in want else 1
        return liking

    async def try_builds(self, ms, m, used, cur):
        others = used - set(m.artifacts)
        opts = [m.artifacts] + [c[1] for c in candidates(m, others, (0, 20, 45), styles(m), self.worn(ms, m)) if not self.clash(ms, m, c[1])]
        r = await self.pick(ms, opts, 24, lambda o: setattr(m, 'artifacts', list(o)), recheck=5, longer=6, liking=self.usual(m))
        used.clear()
        used.update(others, m.artifacts)
        return r

    async def try_pairs(self, ms, used, cur):
        """Change the sets of two characters at once. One at a time cannot swap a set from one to the other."""
        free = sorted((m for m in ms if not m.locked), key=lambda m: -cur['dmg'].get(m.key, 0))
        if len(free) < 2:
            return cur
        now = {m.key: m.artifacts for m in free}
        opts = [now]
        for a, b in itertools.combinations(free, 2):
            others = used - set(a.artifacts) - set(b.artifacts)
            for one in self.set_builds(a, others):
                a.artifacts = one
                if not self.clash([m for m in ms if m is not b], a, one):
                    opts += [{**now, a.key: one, b.key: two} for two in self.set_builds(b, others | set(one)) if not self.clash(ms, b, two)]
            a.artifacts = now[a.key]

        def wear(o):
            for m in free:
                m.artifacts = list(o[m.key])
        likes = [(m.key, self.usual(m)) for m in free]
        cur = await self.pick(ms, opts, 15, wear, recheck=8, longer=12, liking=lambda o: math.prod(f(o[k]) for k, f in likes))
        for ids in now.values():
            used.difference_update(ids)
        for m in free:
            used.update(m.artifacts)
        return cur

    async def try_bursts(self, ms, used, cur):
        """Supports with and without their burst, each with fitting pieces. Changing only the rotation cannot find this:
        pieces picked for a support that never bursts leave too little energy to start."""
        for m in list(ms):
            full = m.p['support'] or m.p['carry']
            skill = next(iter(variants(full)), None)
            if m.carry or m.locked or m.rotation_locked or not skill or 'Q' in skill:
                continue
            now, others = (m.rotation, m.artifacts), used - set(m.artifacts)
            other = skill if 'Q' in m.script else full
            opts = [now] + [(other, c[1]) for c in candidates(m, others, (0, 20, 45), styles(m), self.worn(ms, m)) if not self.clash(ms, m, c[1])]

            def play(o, m=m):
                m.rotation, m.artifacts = o[0], list(o[1])
            like = self.usual(m)
            cur = await self.pick(ms, opts, 24, play, recheck=6, longer=8, liking=lambda o: like(o[1]))
            used.clear()
            used.update(others, m.artifacts)
        return cur

    async def try_weapons(self, ms, m, used_w, cur):
        mine = m.weapon
        opts = [mine] + [w for w in self.r.usable_weapons(m.key) if w['id'] not in used_w]
        if m.limit:
            def still(w):
                m.weapon = w
                return meets(m, m.artifacts)
            opts = [mine] + [w for w in opts[1:] if still(w)]
            m.weapon = mine
        r = await self.pick(ms, opts[:16], 60, lambda w: setattr(m, 'weapon', w))
        if mine:
            used_w.discard(mine['id'])
        if m.weapon:
            used_w.add(m.weapon['id'])
        return r

    async def swap_pieces(self, ms, m, used, cur, rounds=2):
        """Try single-piece swaps, judged by the whole team's DPS."""
        judges = [(allowed_mains(m, k), Scorer(m, m.er, k)) for k in styles(m)]
        for _ in range(rounds):
            now = list(m.artifacts)
            others = used - set(now)
            by_slot = {self.r.artifacts[i].slot: i for i in now}
            opts = [now]
            for s in SLOTS:
                if s in m.limit.get('locks', {}):
                    continue
                for mains, sc in judges:
                    pool = []
                    for a in self.r.artifacts.values():
                        if a.slot != s or a.id in used or a.id in m.avoid or (s in mains and a.main not in mains[s]):
                            continue
                        new = [i for i in now if i != by_slot.get(s)] + [a.id]
                        t = {}
                        for i in new:
                            for k, v in self.r.artifacts[i].stats.items():
                                t[k] = t.get(k, 0) + v
                        same = four(self.r, new) == four(self.r, now)
                        if (same or not (m.sets or self.clash(ms, m, new))) and meets(m, new):
                            pool.append((sc(t) * (1 if same else .8), new))
                    opts += [n for _, n in sorted(pool, key=lambda x: -x[0])[:6 if len(judges) == 1 else 4] if n not in opts]
            cur = await self.pick(ms, opts, 24, lambda o: setattr(m, 'artifacts', list(o)), recheck=5, longer=8, liking=self.usual(m))
            used.clear()
            used.update(others, m.artifacts)
            if m.artifacts == now:
                break
        return cur

    async def tune_rotation(self, ms):
        """Try every support order together with small variants (no burst, burst first, one normal after the skill)."""
        sup, car = [m for m in ms if not m.carry], [m for m in ms if m.carry]
        fixed = {m.key: m.rotation for m in sup if m.rotation and m.rotation_locked}
        ways = [[fixed[m.key]] if m.key in fixed else list(dict.fromkeys([m.p['support'] or m.p['carry']] + variants(m.p['support'] or m.p['carry']))) for m in sup]
        now = (list(ms), [m.rotation or m.script for m in sup])

        def play(o):
            ms[:] = o[0]
            for m, rot in zip(sup, o[1]):
                m.rotation = rot
        opts = [(list(p) + car, list(w)) for w in itertools.product(*ways) for p in itertools.permutations(sup)]
        r = await self.pick(ms, [now] + opts, 9, play, recheck=8, longer=12,
                            liking=lambda o: 1 + .004 * sum('Q' not in rot for rot in o[1]))
        for m in car:
            if not m.rotation_locked and m.p.get('alts'):
                r = await self.pick(ms, [m.rotation] + [None] + m.p['alts'], 60, lambda v, m=m: setattr(m, 'rotation', v), .008)
        return r

    # ----- results for the page
    async def report(self, ms, it=300, script=None):
        r = (await self.sims([config(ms, self.st, it, script)]))[0]
        if r.get('err'):
            raise UserError(clean(r['err']))
        out = []
        for m, c in zip(ms, r['chars']):
            stats = sheet(m, m.artifacts)
            gw = m.weapon and GAME['weapons'][m.weapon['key']]
            est = m.g['unofficial'] or bool(gw and (gw['unofficial'] or not gw['sim'])) or any(self.r.artifacts[i].set == 'EpochalAdvent' for i in m.artifacts)
            out.append(dict(key=m.key, name=m.g['name'], ele=m.g['ele'], carry=m.carry, dps=c['dps'], cons=m.c['cons'], level=m.c['level'], whatIf=changes(self.real[m.key], m.c),
                            abils=sorted(c['abils'].items(), key=lambda x: -x[1])[:6], sets=describe(self.r, m.artifacts), estimate=est,
                            weapon=m.weapon and dict(id=m.weapon['id'], name=gw['name'], refine=m.weapon.get('refinement', 1), sim=bool(gw['sim'])),
                            artifacts=[self.r.artifacts[i].show() for i in m.artifacts], stats=stats, rotation=m.script, rotationName=profiles.style_name(m.key, m.p, m.script, m.carry), sustain=m.p['sustain'],
                            limits=told(m) if m.limit and not m.locked else None))
        tags = []
        if any(x['estimate'] for x in out):
            tags.append('estimate')
        return dict(dps=r['dps'], low=r['low'], sd=r['sd'], chars=out, estimate=bool(tags), sustain=any(m.p['sustain'] for m in ms), recorded=recorded([m.key for m in ms]),
                    script=script, spec=[dict(key=m.key, carry=m.carry, weapon=m.weapon and m.weapon['id'], artifacts=m.artifacts, rotation=m.script, asif=m.asif) for m in ms])

    # ----- suggestions
    def pool(self, exclude=(), min_level=80):
        return [k for k, c in self.r.chars.items() if GAME['chars'][k]['sim'] and c['level'] >= min_level and k not in exclude and PROFILES[k]['support']]

    async def rank(self, carry, must=(), exclude=(), min_level=80, sustain=True, lo=0.0, hi=1.0, keep=16, label='', extra=()):
        """Ranks teams for one carry with quick builds. Returns [(dps, [keys])]."""
        name = GAME['chars'][carry]['name']
        pool = [k for k in self.pool(set(exclude) | {carry} | set(must), min_level)]
        free = 3 - len(must)
        cm = self.quick_build(carry, True)
        self.say(f'{label}Preparing builds', lo)
        for k in list(pool) + list(must):
            self.quick_build(k, False)
            if self.stop():
                raise Stopped()
        ok = lambda ks: sum(k.startswith('Traveler') for k in (*ks, carry)) < 2
        team = lambda ks: [self.quick[k, False] for k in ks] + [cm]
        if free <= 0:
            combos = [tuple(must)]
        else:
            if free >= 2 and len(pool) > keep:
                pairs = [p for p in itertools.combinations(pool, 2) if ok(p)]
                rs = await self.sims([config(team((*must, *p)), self.st, 6) for p in pairs], f'{label}{name}: trying {len(pairs)} support pairs', lo, lo + (hi - lo) * .4)
                val = {k: [] for k in pool}
                for p, x in zip(pairs, rs):
                    for k in p:
                        val[k].append(x['dps'])
                score = {k: sum(sorted(v)[-6:]) for k, v in val.items()}
                order = sorted(pool, key=lambda k: -score[k])
                short = order[:keep]
                if sustain:
                    short += [k for k in order if PROFILES[k]['sustain'] and k not in short][:4]
            else:
                short = pool
            combos = [(*must, *c) for c in itertools.combinations(short, free) if ok(c)]
            if sustain:
                combos = [c for c in combos if any(PROFILES[k]['sustain'] for k in (*c, carry))] or combos
        for x in extra:
            for k in x:
                self.quick_build(k, False)
        combos += [tuple(x) for x in extra if len(x) == 3 and not any(set(x) == set(c) for c in combos)]
        at = lambda f: lo + (hi - lo) * f
        rs = await self.sims([config(team(c), self.st, 9) for c in combos], f'{label}{name}: comparing {len(combos)} full teams', at(.4), at(.65))
        first = sorted(((x['dps'], tuple(c)) for c, x in zip(combos, rs) if not x.get('err')), key=lambda x: -x[0])
        extra = [tuple(x) for x in extra if len(x) == 3]
        # Second look: which set the on-field character should wear depends on the team.
        again = list(dict.fromkeys([c for _, c in first[:300]] + extra))
        builds = self.carry_sets(cm)
        teams = {c: [self.quick[k, False] for k in c] + [copy.copy(cm)] for c in again}
        fit = dict(zip(again, await self.fit_carries([(teams[c], builds, self.st) for c in again], f'{label}{name}: testing sets in the best {len(again)} teams', at(.65), at(.8))))
        # Third look: the order of the supports and whether they burst can change a team by 20%.
        last = list(dict.fromkeys(sorted(again, key=lambda c: -fit[c])[:140] + extra))
        tries = {}       # without repeats: some supports have no burst to leave out
        for c in last:
            car = teams[c][-1]
            for perm in itertools.permutations(teams[c][:-1]):
                ms = [*perm, car]
                keep = [m.rotation for m in ms]
                for burst in (True, False):
                    if not burst:
                        for m in ms[:-1]:
                            if m.rotation_locked:
                                continue
                            parts = [p for p in split_parts(m.p['support']) if p.strip().startswith('E')]
                            m.rotation = '|'.join(parts).strip() or None
                    tries[config(ms, self.st, 9)] = c
                for m, x in zip(ms, keep):
                    m.rotation = x
        top = {}
        for c, x in zip(tries.values(), await self.sims(list(tries), f'{label}{name}: testing support order in the best {len(last)} teams', at(.8), hi)):
            if not x.get('err'):
                top[c] = max(top.get(c, 0), x['dps'])
        # The rest get the typical gain, not the largest one, or teams nobody looked at twice would pass teams that were checked.
        by_order = typical(top[c] / fit[c] for c in top if fit[c])
        by_set = typical(fit[c] / d for d, c in first[:300] if fit.get(c) and d > 0)
        rest = [(fit[c] * by_order * .95 if fit.get(c) else d * by_set * by_order * .95, list(c)) for d, c in first if c not in top]
        return sorted([(d, list(c)) for c, d in top.items()] + rest, key=lambda x: -x[0])

    async def scout(self, exclude=(), min_level=80, sustain=True, known=(), lo=0.0, hi=1.0, must=(), also=()):
        """A quick look at everyone who can stay on the field: {character: [(dps, [three supports])]}, best first. Only good enough to
        decide who deserves the thorough search in rank(). known: recorded teams as [on-field character, others]."""
        free = self.pool(exclude, min_level)
        cars = [k for k, c in self.r.chars.items() if GAME['chars'][k]['sim'] and PROFILES[k]['carry'] and (k in also or c['level'] >= min_level and k not in exclude)]
        text, at = f'Looking who should stay on the field: {len(cars)} characters', lambda f: lo + (hi - lo) * f
        self.say('Preparing builds', lo)
        for k in {*free, *must}:
            self.quick_build(k, False)
            if self.stop():
                raise Stopped()
        team = lambda c, ks: [self.quick[k, False] for k in ks] + [self.quick_build(c, True)]
        mates = {c: [k for k in free if k != c and k not in must and not trav({k}, {c, *must})] for c in cars}
        ask = [(c, ks) for c in cars for ks in [(), *((k,) for k in mates[c])]]
        duo = {a: 0 if x.get('err') else x['dps'] for a, x in zip(ask, await self.sims([config(team(c, ks), self.st, 6) for c, ks in ask], text, at(0), at(.25)))}
        need, guess, tries = [k for k in must], {}, []
        for c in cars:
            solo, got = max(duo[c, ()], 1), [k for k in need if k != c]
            add = {k: duo[c, (k,)] / solo for k in mates[c]}
            order = sorted(add, key=lambda k: -add[k])
            short = order[:18] + [k for k in order[18:] if PROFILES[k]['sustain']][:3]
            every = [(*got, *x) for x in itertools.combinations(short, max(0, 3 - len(got))) if sum(k.startswith('Traveler') for k in (*x, c)) < 2]
            if sustain:
                every = [x for x in every if any(PROFILES[k]['sustain'] for k in (*x, c))] or every
            guess[c] = {frozenset(x): math.prod(add.get(k, 1) for k in x) for x in every}
            real = [tuple(t[1:]) for t in known if t[0] == c and set(got) <= set(t[1:]) <= {*free, *must}]
            tries += [(c, x) for x in dict.fromkeys([*sorted(every, key=lambda x: -guess[c][frozenset(x)])[:50], *real])]
        full = {}
        for a, x in zip(tries, await self.sims([config(team(c, ks), self.st, 6) for c, ks in tries], text, at(.25), at(.5))):
            if not x.get('err'):
                full[a] = x['dps']
        # The set an on-field character wears by default can be wrong for the team, and two supports can be worth much more together
        # than each alone. So the best trios choose the set, then every teammate of the best one is swapped for everybody else.
        fit, wear = {}, {}
        async def dress(n, f, t):
            again = [a for c in cars for a in sorted((a for a in full if a[0] == c), key=lambda a: -fit.get(a, full[a]))[:n] if a not in fit]
            ms = [[*team(c, ks)[:-1], copy.copy(self.quick[c, True])] for c, ks in again]
            for (c, ks), m, d in zip(again, ms, await self.fit_carries([(m, self.carry_sets(m[-1]), self.st) for m in ms], text, at(f), at(t))):
                fit[c, ks] = d
                if d >= max(v for a, v in fit.items() if a[0] == c):
                    wear[c] = m[-1]
        await dress(5, .5, .6)
        cars = [c for c in cars if c in wear]
        for f in (.6, .8):
            tries, seen = [], {(a[0], frozenset(a[1])) for a in full}
            for c in cars:
                ks = max((a for a in fit if a[0] == c), key=fit.get)[1]
                for out_k in ks:
                    for k in mates[c] if out_k not in must else ():
                        new = tuple(k if x == out_k else x for x in ks)
                        if k in ks or (c, frozenset(new)) in seen or sum(x.startswith('Traveler') for x in (*new, c)) > 1 or sustain and not any(PROFILES[x]['sustain'] for x in (*new, c)):
                            continue
                        seen.add((c, frozenset(new)))
                        tries.append((c, new))
            for (c, ks), x in zip(tries, await self.sims([config([*team(c, ks)[:-1], wear[c]], self.st, 6) for c, ks in tries], text, at(f), at(f + .15))):
                if not x.get('err'):
                    full[c, ks] = x['dps']
            await dress(4, f + .15, f + .2)
            cars = sorted(cars, key=lambda c: -max(v for a, v in fit.items() if a[0] == c))[:16]
        out = {}
        for c in dict.fromkeys(a[0] for a in fit):
            mine = {a[1]: full[a] for a in full if a[0] == c}
            if not mine:
                continue
            up = typical(d / full[a] for a, d in fit.items() if a[0] == c and full[a])
            rate = typical(d / guess[c][frozenset(k)] for k, d in mine.items() if guess[c].get(frozenset(k)))
            rows = {frozenset(k): (d * up, list(k)) for k, d in mine.items()}
            rows.update({frozenset(a[1]): (d, list(a[1])) for a, d in fit.items() if a[0] == c})
            for k, g in guess[c].items():       # the rest are only guesses, for plans where the favourites are taken
                rows.setdefault(k, (g * rate * up * .9, list(k)))
            out[c] = sorted(rows.values(), key=lambda x: -x[0])
        return out

    def leads(self, seen, groups, fixed, most):
        """Who to search thoroughly: the on-field characters of the best quick plans. groups(candidates) gives [(value, [characters])]."""
        fixed, out = [k for k in fixed if k in seen], list(fixed)
        # Strong characters often want the same supports, so also ask who is best once the favourite teams are taken.
        gone, cands = set(), list(fixed)
        for size in (4, 7, 9, 11):
            best = sorted(((d * carry_factor(c, [*k, c]), c, k) for c in seen for d, k in next(([x] for x in seen[c] if not gone & {c, *x[1]}), [])), key=lambda x: -x[0])
            cands += [c for _, c, _ in best if c not in cands][:max(0, size - len(cands))]
            if best:
                gone |= {best[0][1], *best[0][2]}
        for _, who in sorted(groups(cands), key=lambda x: -x[0]):
            new = [c for c in who if c not in out]
            if set(fixed) <= set(who) and len(out) + len(new) <= most:
                out += new
        return out

    async def suggest(self, carry, must=(), exclude=(), min_level=80, sustain=True, top=5, weapons=False, known=()):
        """The strongest teams for one carry. known holds teams real players recorded: the first quick rounds can miss a good one,
        so the best two that respect the player's choices are always built and shown. Without a carry, the best few are found first."""
        if not carry:
            return await self.suggest_any(must, exclude, min_level, sustain, top, weapons, known)
        pool = set(self.pool(exclude, min_level))
        self.check([carry, *must, *pool])
        known = [tuple(t) for t in known if set(must) <= set(t) and set(t) <= pool | set(must) and (not sustain or any(PROFILES[k]['sustain'] for k in (*t, carry)))]
        ranked = await self.rank(carry, must, exclude, min_level, sustain, 0, .5, extra=known)
        if not ranked:
            raise UserError('No team fits these limits. Lower the minimum level or remove an exclusion.')
        ranked = list({frozenset(ks): (d, ks) for d, ks in reversed(ranked)}.values())[::-1]      # the same four in another order is one team
        ranked.sort(key=lambda x: -x[0])
        real = [x for x in ranked if any(set(x[1]) == set(t) for t in known)][:min(2, top - 1)]
        missing = [x for x in real if x not in ranked[:top]]
        ranked[:top] = ranked[:top - len(missing)] + missing
        out = []
        for i, (_, ks) in enumerate(ranked[:top]):
            spec = [dict(key=k) for k in ks] + [dict(key=carry, carry=True)]
            out.append(await self.optimise(spec, weapons=weapons, lo=.5 + .5 * i / top, hi=.5 + .5 * (i + 1) / top, label=f'Team {i + 1} of {top}: '))
            out[-1]['known'] = any(set(ks) == set(t) for t in known)
        return dict(teams=sorted(out, key=lambda x: -x['dps']), compared=len(ranked))

    async def suggest_any(self, must, exclude, min_level, sustain, top, weapons, known):
        """The strongest teams whoever stays on the field. Here known teams are [on-field character, others]."""
        self.check([*must, *self.pool(exclude, min_level)])
        seen = await self.scout(exclude, min_level, sustain, known, 0, .2, must)
        cars = self.leads({c: x for c, x in seen.items() if x}, lambda cands: [(max(d * carry_factor(c, [*k, c]) for d, k in seen[c][:20]), [c]) for c in cands], [], 3)
        if not cars:
            raise UserError('No team fits these limits. Lower the minimum level or remove an exclusion.')
        rows = {}
        for i, c in enumerate(cars):
            others, free = [k for k in must if k != c], {*self.pool(exclude, min_level), *must}
            extra = [tuple(t[1:]) for t in known if t[0] == c and set(others) <= set(t[1:]) <= free]
            for d, ks in await self.rank(c, others, exclude, min_level, sustain, .2 + .1 * i, .3 + .1 * i, extra=extra):
                four, d = frozenset((c, *ks)), d * carry_factor(c, [*ks, c])
                if d > rows.get(four, (0,))[0]:
                    rows[four] = (d, c, ks)
        best, out, real = sorted(rows.values(), key=lambda x: -x[0]), [], {frozenset(t) for t in known}
        first = [next(x for x in best if x[1] == c) for c in cars if any(x[1] == c for x in best)][:top]       # everyone's best team is worth seeing
        best = sorted(first + [x for x in best if x not in first][:top - len(first)], key=lambda x: -x[0])
        for i, (_, c, ks) in enumerate(best):
            out.append(await self.optimise([dict(key=k) for k in ks] + [dict(key=c, carry=True)], weapons=weapons, lo=.5 + .5 * i / len(best), hi=.5 + .5 * (i + 1) / len(best), label=f'Team {i + 1} of {len(best)}: '))
            out[-1]['known'] = frozenset((c, *ks)) in real
        return dict(teams=sorted(out, key=lambda x: -x['dps']), compared=len(rows))

    async def best_build(self, spec, key, worn=True):
        """The best weapon and artifacts for one character, judged by the damage of their whole team.
        Also says what every other weapon and set would give. With worn, the teammates keep the gear they have on."""
        spec, wear = [dict(s) for s in spec], {s['key']: self.r.equipped(s['key']) for s in spec}
        full = lambda k: len({self.r.artifacts[i].slot for i in wear[k]}) == 5
        chosen = next(s for s in spec if s['key'] == key).get('weapon') is not None or self.limits.get(key, {}).get('weapon') is not None
        for s in spec:
            if worn and s['key'] != key:
                if full(s['key']):
                    s['artifacts'] = wear[s['key']]
                if s.get('weapon') is None and self.r.chars[s['key']]['weapon'] is not None:
                    s['weapon'] = self.r.chars[s['key']]['weapon']
        sets = {s['key']: s.get('sets') for s in spec}
        res = await self.optimise(spec, weapons=True, hi=.6)
        name = GAME['chars'][key]['name']

        def again(sp):
            ms = self.members([dict(s, sets=sets[s['key']]) for s in sp])
            for m in ms:        # what was found by trying may still change; what the player chose may not
                m.rotation_locked = bool(self.typed(spec, m.key) or self.limits.get(m.key, {}).get('play', {}).get('field' if m.carry else 'off'))
            return ms, next(m for m in ms if m.key == key)

        def now_is():
            return me.weapon, list(me.artifacts), list(ms), {m.key: m.rotation for m in ms}

        def wear_it(o):
            me.weapon, me.artifacts = o[0], list(o[1])
            if len(o) > 2:
                ms[:] = o[2]
                for m in ms:
                    m.rotation = o[3][m.key]
        ms, me = again(res['spec'])
        others = {i for m in ms if m is not me for i in m.artifacts}
        arms = {m.weapon['id'] for m in ms if m is not me and m.weapon} | {w for w, k in self.weapon_owner.items() if k != key}
        wid = lambda w: w and w['id']
        best = now_is()

        # Every weapon gets its own best artifacts: judging them all with the pieces picked for one weapon would favour that one.
        mine, seen = [me.weapon] if me.weapon else [None], set()
        if me.weapon:
            seen.add((me.weapon['key'], me.weapon.get('refinement', 1)))
        for w in [] if chosen else self.r.usable_weapons(key) or self.r.usable_weapons(key, 1):
            kind = (w['key'], w.get('refinement', 1))
            if w['id'] not in arms and kind not in seen:
                seen.add(kind)
                mine.append(w)
        kept = [best[1]] + [wear[key]] * (full(key) and not set(wear[key]) & (others | me.avoid) and not self.clash(ms, me, wear[key]) and (not me.sets or four(self.r, wear[key]) in me.sets))
        tries = []
        for w in mine[:14]:
            me.weapon = w
            tries += [(w, ids) for ids in kept if wid(w) == wid(best[0]) and ids is best[1] or meets(me, ids)]
            tries += [(w, ids) for ids in self.set_builds(me, others) if meets(me, ids) and not self.clash(ms, me, ids)]

        async def test(opts, n, text, lo, hi):
            cfgs = []
            for o in opts:
                wear_it(o)
                cfgs.append(config(ms, self.st, n))
            return [0 if r.get('err') else r['dps'] for r in await self.sims(cfgs, text, lo, hi)]
        rough = await test(tries, 20, f'Comparing {len(mine[:14])} weapons on {name}', .6, .72)
        short, by = [], {}
        for d, o in sorted(zip(rough, tries), key=lambda x: -x[0]):
            by.setdefault(wid(o[0]), []).append(o)
        for v in by.values():
            short += v[:3]
        fine = sorted(zip(await test(short, 120, f'Checking the best sets for each weapon', .72, .82), short), key=lambda x: -x[0])
        # The closest rivals are fine-tuned like the winner was, or the comparison would not be fair.
        rivals = [best] + [v for v in {wid(o[0]): o for _, o in reversed(fine)}.values() if wid(v[0]) != wid(best[0])][::-1][:4] + [o for _, o in fine[:1] if wid(o[0]) == wid(best[0])]
        for n, o in enumerate(rivals[1:], 1):
            self.say(f'Fine-tuning pieces on {name}', .82 + .012 * n)
            wear_it(best)
            wear_it(o)
            await self.swap_pieces(ms, me, others | set(o[1]), None, 1)
            await self.tune_rotation(ms)
            rivals[n] = now_is()
        exact = sorted(zip(await test(rivals, 400, None, 0, 1), range(len(rivals))), key=lambda x: (-x[0] * (1.004 if x[1] == 0 else 1)))
        best = rivals[exact[0][1]]
        fine = [(d, rivals[n]) for d, n in exact] + fine
        wear_it(best)

        # What they wear now, with the same chance to pick the best support order
        now, base = None, [dict(key=s['key'], carry=s['carry'], weapon=self.r.chars[s['key']]['weapon'] if s['key'] == key or not worn else s['weapon'], asif=s['asif'], rotation=self.typed(spec, s['key']),
                               artifacts=wear[s['key']] if full(s['key']) else s['artifacts']) for s in res['spec']]
        ids = [i for s in base for i in s['artifacts']]
        if full(key) and len(ids) == len(set(ids)) and base[[s['key'] for s in base].index(key)]['weapon'] is not None:
            self.say('Simulating what they wear now', .87)
            old, was = again(base)
            await self.tune_rotation(old)
            now = await self.report(old, 400)
            top = await self.measure(ms, 400)
            allowed = meets(was, was.artifacts) and (not was.sets or four(self.r, was.artifacts) in was.sets) and (not chosen or wid(was.weapon) == wid(me.weapon)) and not set(was.artifacts) & was.avoid
            if worn and allowed and now['dps'] >= top['dps']:
                ms, me = old, was
                best = now_is()

        self.say(f'Comparing sets on {name}', .93)
        out = {}
        wear_it(best)
        builds = [ids for ids in self.set_builds(me, others) if meets(me, ids) and not self.clash(ms, me, ids)]
        for d, ids in zip(await test([(best[0], b, *best[2:]) for b in builds], 120, None, 0, 1), builds):
            out[describe(self.r, ids)] = max(d, out.get(describe(self.r, ids), 0))
        wear_it(best)
        final = await self.report(ms, 400)
        out[describe(self.r, best[1])] = final['dps']
        weapons = {wid(best[0]): (final['dps'], *best[:2])}
        for d, o in fine:
            weapons.setdefault(wid(o[0]), (d, *o[:2]))
        holder = {c['weapon']: k for k, c in self.r.chars.items() if c['weapon'] is not None}
        final['usedWeapons'] = [m.weapon['id'] for m in ms if m.weapon]
        return dict(teams=[final], key=key, now=now and dict(dps=now['dps'], char=next(c for c in now['chars'] if c['key'] == key)), rebuilt=[m.g['name'] for m in ms if worn and m is not me and not full(m.key)],
                    weapons=[dict(name=GAME['weapons'][w['key']]['name'], refine=w.get('refinement', 1), level=w.get('level', 1), dps=min(d, final['dps']) if wid(w) != wid(best[0]) else d, sets=describe(self.r, ids), best=wid(w) == wid(best[0]),
                                  owner=GAME['chars'][holder[w['id']]]['name'] if holder.get(w['id'], key) != key else None) for d, w, ids in sorted(weapons.values(), key=lambda x: -x[0]) if w],
                    sets=[dict(name=n, dps=min(d, final['dps']), best=n == describe(self.r, best[1])) for n, d in sorted(out.items(), key=lambda x: -x[1])])

    def as_worn(self, spec):
        """The team with the artifacts everyone wears. Also names those who do not wear a full set, whose pieces get chosen."""
        spec, rebuilt = [dict(s) for s in spec], []
        for s in spec:
            on = self.r.equipped(s['key'])
            if s['key'] in self.r.chars and len({self.r.artifacts[i].slot for i in on}) == 5 and (not s.get('sets') or four(self.r, on) in s['sets']):
                s['artifacts'] = on
            else:
                rebuilt.append(GAME['chars'][s['key']]['name'])
        return spec, rebuilt

    async def upgrades(self, spec, fresh=True):
        """What each possible upgrade adds to this team's damage, with the gear everyone wears and the same rotation."""
        spec, rebuilt = self.as_worn(spec)
        res = await self.optimise(spec, hi=.35)
        ms, items, cfgs = self.members(res['spec']), [], []

        def add(m, kind, now, to, how, group='farm', **more):
            old = m.c, m.weapon, m.roster
            how(m)
            cfgs.append(config(ms, self.st, 200))
            m.c, m.weapon, m.roster = old
            items.append(dict(key=m.key, name=m.g['name'], ele=m.g['ele'], kind=kind, now=now, to=to, group=group, **more))

        def asif(**x):
            return lambda m: setattr(m, 'c', as_if(m.c, x))
        for m in ms:
            c, w = m.c, m.weapon
            top = {80: 8, 70: 6, 60: 4, 50: 2, 40: 1, 20: 1}.get(c['cap'], 10)       # talents wait for the character's ascension
            for t in ('auto', 'skill', 'burst'):
                now = c['talent'].get(t, 1)
                goals = [g for g in (6, 8, 9, 10) if now < g <= top] or ([top] if now < top else [])
                for g in dict.fromkeys(goals[:1] + goals[-1:]):
                    add(m, t, now, g, asif(**{t: g}), mora=sum(MORA[now - 1:g - 1]), weekly=sum(WEEKLY[now - 1:g - 1]), crown=int(g == 10), last=g != goals[0])
            goals = [v for v in (40, 50, 60, 70, 80, 90) if v > c['level']]
            for g in dict.fromkeys(goals[:1] + goals[-1:]):
                add(m, 'level', c['level'], g, asif(level=g), last=g != goals[0])
            if w and GAME['weapons'][w['key']]['sim']:
                g = GAME['weapons'][w['key']]
                full = 90 if g['rarity'] >= 3 else 70
                if w.get('level', 1) < full:
                    add(m, 'weapon', w.get('level', 1), full, lambda m: setattr(m, 'weapon', dict(m.weapon, level=full, ascension=6 if full == 90 else 4)), what=g['name'])
                if w.get('refinement', 1) < 5 and g['rarity'] >= 3:
                    add(m, 'refine', w.get('refinement', 1), w.get('refinement', 1) + 1, lambda m: setattr(m, 'weapon', dict(m.weapon, refinement=m.weapon.get('refinement', 1) + 1)), 'copies', what=g['name'])
            if c['cons'] < 6:
                add(m, 'cons', c['cons'], c['cons'] + 1, asif(cons=c['cons'] + 1), 'copies')
            low = [i for i in m.artifacts if self.r.artifacts[i].level < (20 if self.r.artifacts[i].rarity >= 5 else 16)]
            if low:
                better = copy.copy(self.r)
                better.artifacts = {**self.r.artifacts, **{i: self.r.artifacts[i].levelled() for i in low}}
                add(m, 'artifacts', min(self.r.artifacts[i].level for i in low), 20, lambda m: setattr(m, 'roster', better), what=len(low))
        # The team as it is runs as often as all upgrades of one character together, because every gain is measured against it.
        rs = await self.sims([config(ms, self.st, 3000)] + cfgs, f'Trying {len(cfgs)} upgrades', .35, .6)
        # Close calls again, for longer, so that luck does not decide the order.
        order = sorted(range(len(cfgs)), key=lambda i: -rs[i + 1]['dps'])
        best = [i for i in order if not rs[i + 1].get('err')][:20]
        more = await self.sims([cfgs[i].replace('iteration=200 ', 'iteration=1000 ', 1) for i in best], 'Checking the best ones again', .6, .7)
        for i, x in zip(best, more):
            rs[i + 1] = x
        base, out = rs[0]['dps'], []
        for x, r in zip(items, rs[1:]):
            if not r.get('err'):
                out.append(dict(x, gain=r['dps'] / base - 1))
        for x in [x for x in out if x.get('last')]:          # the way to the top belongs to the row of its next step
            row = next((y for y in out if not y.get('last') and (y['key'], y['kind']) == (x['key'], x['kind'])), None)
            if row:
                row['top'], row['topGain'] = x['to'], x['gain']
        swap = None
        if fresh and not all(self.typed(spec, s['key']) and s.get('sets') for s in spec):
            again = await self.optimise([dict({k: v for k, v in s.items() if k != 'artifacts'}, weapon=next(m.weapon and m.weapon['id'] for m in ms if m.key == s['key'])) for s in spec], lo=.7, label='Artifacts you own: ')
            swap = again['dps'] / res['dps'] - 1
        return dict(teams=[res], items=sorted((x for x in out if not x.get('last')), key=lambda x: -x['gain']), swap=swap, rebuilt=rebuilt)

    def typed(self, spec, key):
        """The rotation the player chose for this team, if any."""
        return next((s.get('rotation') for s in spec if s['key'] == key), None)

    async def split(self, carries, exclude=(), min_level=80, sustain=True, goal='bosses', weapons=False):
        """Three teams from the whole roster. Supports go wherever they make the hardest fight easier."""
        ready = [k for k in {*self.pool(exclude, min_level), *carries} if k not in exclude]
        if len(ready) < 12:
            raise UserError(f'Three teams need 12 different characters, but only {len(ready)} of yours can be used at level {min_level} or higher. ' + ('Lower the level, or use' if min_level > 1 else 'Use') + ' Best team for a single team.')
        self.check(ready)
        known = [r for rs in self.proven()['bosses'].values() for r in rs]
        done, data = self.known_teams(), load_bosses()

        fixed, lo = carries if len(carries) < 3 else [], 0

        def trios(ranks, carries, most=900, wide=140):
            found = []
            for trio in itertools.combinations(carries, 3):
                if not set(fixed) <= set(trio):
                    continue
                lists = [[(d, frozenset(k), k) for d, k in ranks[c] if not set(k) & set(trio)][:most] for c in trio]
                for bosses in itertools.permutations(range(3)):
                    scored = []
                    for c, bi, rows in zip(trio, bosses, lists):
                        b = data['bosses'][bi]
                        res = b.get('res', {}).get(GAME['chars'][c]['ele'], b['resist'])
                        gain = (1 - res if res >= 0 else 1 - res / 2) / .9
                        if goal != 'bosses':
                            scored.append([(d, f, k) for d, f, k in rows])
                        else:
                            scored.append(sorted(((boss_room(b, d * gain, [*k, c], c, data) + cleared(b['name'], [*k, c], done), f, k) for d, f, k in rows), key=lambda x: -x[0]))
                    found += [(v, [dict(boss=bi, carry=c, keys=x[2]) for c, bi, x in zip(trio, bosses, abc)]) for v, abc in disjoint(scored, goal, wide)]
                    if goal != 'bosses':
                        break
            return found

        if len(carries) < 3:
            seen = await self.scout(exclude, min_level, sustain, [[r['carry'], *(x['key'] for x in r['team'] if x['key'] != r['carry'])] for r in known], 0, lo := .15, also=fixed)
            for most, wide in ((150, 25), (900, 140)):       # the second only for small accounts, where good teams share a lot
                carries = self.leads(seen, lambda cands: [(v, [p['carry'] for p in plan]) for v, plan in trios(seen, cands, most, wide)], fixed, 5)
                if len(carries) > 2:
                    break
            if len(carries) < 3:
                raise UserError('Could not make three teams without sharing characters. Lower the minimum level.')
        ranks, n = {}, len(carries)
        for i, c in enumerate(carries):
            extra = [[x['key'] for x in r['team'] if x['key'] != c] for r in known if any(x['key'] == c for x in r['team'])]
            extra = [k for k in extra if not set(k) & set(exclude)]
            ranks[c] = (await self.rank(c, (), set(exclude), min_level, sustain, lo + (.4 - lo) * i / n, lo + (.4 - lo) * (i + 1) / n, 20, extra=extra))[:900]
        self.say('Sharing supports between the three teams', .4)
        found = trios(ranks, carries)
        if not found:
            raise UserError('Could not make three teams without sharing characters. Add more on-field picks or lower the minimum level.')
        found.sort(key=lambda x: -x[0])
        return await self.finish([p for _, p in varied(found, 36)], goal, weapons, exclude, min_level, sustain)

    async def finish(self, plans, goal, weapons, exclude=(), min_level=80, sustain=True):
        """Compare whole plans, with every artifact used once, then fully optimise the best few."""
        data = load_bosses()
        bench = goal == 'bosses'
        goal = 'bosses' if goal == 'recorded' else goal
        its, done = goal, self.known_teams()
        trial, kept, error = [], [], None
        for i, plan in enumerate(plans):
            self.say(f'Sharing out artifacts, plan {i + 1} of {len(plans)}', .4 + .15 * i / len(plans))
            if self.stop():
                raise Stopped()
            used = set()
            teams = [self.members([dict(key=k) for k in p['keys']] + [dict(key=p['carry'], carry=True)]) for p in plan]
            try:
                for ms in teams:
                    self.first_builds(ms, used, True)
                for ms in reversed(teams) if i % 2 else teams:
                    self.first_builds(ms, used)
            except Limit as e:       # these three teams would fight over the pieces somebody's limits need
                error = e
                continue
            trial.append(teams)
            kept.append(plan)
        plans = kept
        if not plans:
            raise error
        fit = []
        for plan, teams in zip(plans, trial):
            used = {a for ms in teams for m in ms for a in m.artifacts}
            fit += [(ms, self.carry_sets(ms[-1], used), self.against(data['bosses'][p['boss']])) for p, ms in zip(plan, teams)]
        await self.fit_carries(fit, 'Testing sets in whole plans', .55, .58)
        cfgs, where = [], []
        for i, (plan, teams) in enumerate(zip(plans, trial)):
            for j, (p, ms) in enumerate(zip(plan, teams)):
                s = self.against(data['bosses'][p['boss']])
                for perm in itertools.permutations(ms[:-1]):
                    cfgs.append(config([*perm, ms[-1]], s, 15))
                    where.append((i, j))
        top = {}
        for w, r in zip(where, await self.sims(cfgs, 'Comparing whole plans', .58, .62)):
            if not r.get('err'):
                top[w] = max(top.get(w, 0), r['dps'])

        def room(i):
            return [boss_room(data['bosses'][p['boss']], top.get((i, j), 1), [*p['keys'], p['carry']], p['carry'], data) + cleared(data['bosses'][p['boss']]['name'], [*p['keys'], p['carry']], done) if goal == 'bosses' else top.get((i, j), 1) / 1e5 for j, p in enumerate(plans[i])]
        rooms = {i: room(i) for i in range(len(plans))}
        best = None
        chosen = sorted(rooms, key=lambda i: -comfort(rooms[i], its))[:2]
        for n, i in enumerate(chosen):
            try:
                out = await self.build_plan(plans[i], rooms[i], weapons, .62 + .19 * n, f'Plan {n + 1} of {len(chosen)}, ')
            except Limit as e:
                error = e
                continue
            score = comfort([min(CAP, t['boss']['limit'] / t['boss']['time']) + cleared(t['boss']['name'], [c['key'] for c in t['chars']], done) if goal == 'bosses' else t['dps'] / 1e5 for t in out], its)
            if best is None or score > best[0]:
                best = (score, out)
        if best is None:
            raise error
        if bench:
            best = await self.bench(best, weapons, done, exclude, min_level, sustain)
        return dict(teams=best[1], plans=len(plans))

    async def build_plan(self, plan, rooms, weapons, lo, label):
        """Fully optimise three teams without using anything twice."""
        used, usedw, out, step = set(), set(), [None] * 3, .19 / 3
        order = sorted(range(3), key=lambda j: rooms[j])       # the tightest fight picks first
        spec = lambda p: [dict(key=k) for k in p['keys']] + [dict(key=p['carry'], carry=True)]

        def hold(taken, js):
            """Pieces that later characters with limits need, or None if too little is left for them."""
            left = set(taken)
            try:
                for j in js:
                    self.first_builds(self.members(spec(plan[j])), left, True)
            except Limit:
                return None
            return left - set(taken)
        for m, j in enumerate(order):
            p = plan[j]
            args = (weapons, lo + step * m, lo + step * (m + 1), f'{label}team {m + 1} of 3: ')
            t = await self.optimise(spec(p), used, usedw, *args, thorough=False)
            mine = {a['id'] for ch in t['chars'] for a in ch['artifacts']}
            if hold(used | mine, order[m + 1:]) is None:
                t = await self.optimise(spec(p), used | (hold(used, order[m + 1:]) or set()), usedw, *args, thorough=False)
                mine = {a['id'] for ch in t['chars'] for a in ch['artifacts']}
            used |= mine
            usedw |= set(t['usedWeapons'])
            t['boss'] = (await self.bosses(t['spec']))[p['boss']]
            t['gaps'] = p.get('gaps', [])
            out[j] = t
        return out

    async def bench(self, best, weapons, done, exclude, min_level, sustain=True):
        """Take the tightest team and try everyone who is not playing yet in each support slot."""
        data = load_bosses()
        for rnd in range(2):
            score, out = best
            j = max(range(3), key=lambda i: out[i]['boss']['time'])
            t = out[j]
            boss = next(b for b in data['bosses'] if b['name'] == t['boss']['name'])
            playing = {c['key'] for x in out for c in x['chars']}
            used = {a['id'] for i, x in enumerate(out) if i != j for c in x['chars'] for a in c['artifacts']}
            usedw = {w for i, x in enumerate(out) if i != j for w in x['usedWeapons']}
            carry = next(c['key'] for c in t['chars'] if c['carry'])
            sup = [c['key'] for c in t['chars'] if not c['carry']]
            free = [k for k in self.pool(playing | set(exclude), min_level) if not trav({k}, playing)]
            s = self.against(boss)
            name = GAME['chars'][carry]['name']
            cfgs, where, line_ups = [], [], []
            for out_k in sup:
                for new in [out_k] + free:       # the team as it is goes through the same quick test
                    ks = [k for k in sup if k != out_k] + [new]
                    if new == out_k and out_k != sup[0]:
                        continue
                    if sustain and t['sustain'] and not any(PROFILES[k]['sustain'] for k in (*ks, carry)):
                        continue         # do not swap out the only healer or shielder
                    ms = self.members([dict(key=k) for k in ks] + [dict(key=carry, carry=True)])
                    mine = set(used)
                    try:
                        self.first_builds(ms, mine)
                    except Limit:
                        continue
                    line_ups.append((ms, self.carry_sets(ms[-1], mine), s))
            await self.fit_carries(line_ups, f'Trying the bench in {name}\'s team', .92 + .03 * rnd, .93 + .03 * rnd)
            for ms, _, _ in line_ups:
                for perm in itertools.permutations(ms[:-1]):
                    cfgs.append(config([*perm, ms[-1]], s, 9))
                    where.append(tuple(m.key for m in ms[:-1]))
            top = {}
            for ks, r in zip(where, await self.sims(cfgs, f'Trying the bench in {name}\'s team', .93 + .03 * rnd, .94 + .03 * rnd)):
                if not r.get('err'):
                    top[ks] = max(top.get(ks, 0), r['dps'])
            better = None
            quick = {k: boss_room(boss, d, [*k, carry], carry, data) + cleared(boss['name'], [*k, carry], done) for k, d in top.items()}
            bar = next((v for k, v in quick.items() if set(k) == set(sup)), 0) * .94       # clearly worse ones are not worth the time
            for ks in sorted((k for k, v in quick.items() if set(k) != set(sup) and v >= bar), key=lambda k: -quick[k])[:4]:
                try:
                    x = await self.optimise([dict(key=k) for k in ks] + [dict(key=carry, carry=True)], used, usedw, weapons, .94 + .03 * rnd, .96 + .03 * rnd, f'Trying the bench in {name}\'s team: ', thorough=False)
                except Limit:
                    continue
                x['boss'] = next(b for b in await self.bosses(x['spec']) if b['name'] == boss['name'])
                x['gaps'] = []
                new = [x if i == j else o for i, o in enumerate(out)]
                sc = comfort([min(CAP, o['boss']['limit'] / o['boss']['time']) + cleared(o['boss']['name'], [c['key'] for c in o['chars']], done) for o in new])
                if sc > (better or best)[0] + .02:
                    better = (sc, new)
            if not better:
                break
            best = better
        return best

    # ----- verified clears
    def proven(self):
        """Verified clears this roster can field, with what is missing compared to the video."""
        out = {}
        data = load_clears()
        for boss, clears in data['bosses'].items():
            rows = []
            for c in clears:
                if any(x['key'] not in self.r.chars or not GAME['chars'][x['key']]['sim'] for x in c['team']):
                    continue
                gaps, team = [], []
                for x in c['team']:
                    me = self.r.chars[x['key']]
                    if me['cons'] < x['cons']:
                        gaps.append(f"{GAME['chars'][x['key']]['name']} was C{x['cons']}, yours is C{me['cons']}")
                    if me['level'] < 80:
                        gaps.append(f"{GAME['chars'][x['key']]['name']} is level {me['level']}")
                    team.append(dict(key=x['key'], name=GAME['chars'][x['key']]['name'], ele=GAME['chars'][x['key']]['ele'], weapon=x.get('weapon'), cons=x['cons'], refine=x.get('refine')))
                rows.append(dict(team=team, tier=c['tier'], gaps=gaps, time=c.get('time'), carry=self.guess_carry([x['key'] for x in c['team']])))
            out[boss] = sorted(rows, key=lambda r: (len(r['gaps']), r['tier'] != 'low'))
        return dict(bosses=out, sources=data['sources'])

    @staticmethod
    def known_teams():
        return {b: {frozenset(x['key'] for x in c['team']) for c in cs} for b, cs in load_clears()['bosses'].items()}

    def guess_carry(self, keys):
        return next((k for k in ('Anastasya', 'Sandrone', *keys) if k in keys and PROFILES[k]['carry']), keys[0])

    async def several(self, carries, count, exclude=(), min_level=80, sustain=True, goal='even', weapons=False, known=()):
        """One to four teams for any content, with nobody and nothing used twice. known: recorded teams as [on-field character, others]."""
        carries = list(dict.fromkeys(carries))
        ready = [k for k in {*self.pool(exclude, min_level), *carries} if k not in exclude]
        if len(carries) > 6:
            raise UserError('Pick at most six on-field characters.')
        if len(ready) < count * 4:
            raise UserError(f'{count} teams need {count * 4} different characters, but only {len(ready)} of yours can be used at level {min_level} or higher. Choose fewer teams' + (' or lower the level.' if min_level > 1 else '.'))
        self.check(ready)
        fixed, lo = carries if len(carries) < count else [], 0
        if fixed or not carries:
            seen = await self.scout(exclude, min_level, sustain, known, 0, lo := .2, also=fixed)

            def groups(cands):
                for g in itertools.combinations(cands, count):
                    lists = [[(d * carry_factor(c, [*k, c]), frozenset(k) | {c}) for d, k in seen[c] if not set(k) & set(g)][:300] for c in g]
                    yield from ((v, g) for v, _ in share(lists, goal, want=1, effort=40, wide=20))
            carries = self.leads(seen, groups, fixed, min(6, count + 1))
            if len(carries) < count:
                raise UserError('Could not make these teams without sharing characters. Choose fewer teams or a lower level.')
        ranks, n, free = {}, len(carries), set(self.pool(exclude, min_level))
        real = {frozenset(t) for t in known}
        like = lambda c, ks: 1.03 if frozenset((c, *ks)) in real else 1
        for i, c in enumerate(carries):
            extra = [tuple(t[1:]) for t in known if t[0] == c and set(t[1:]) <= free]
            ranks[c] = (await self.rank(c, (), set(exclude), min_level, sustain, lo + (.5 - lo) * i / n, lo + (.5 - lo) * (i + 1) / n, 20, extra=extra))[:900]
            # nearly as good counts as better when real players have cleared with these four
            ranks[c] = sorted(((d * like(c, k), k) for d, k in ranks[c]), key=lambda x: -x[0])
        self.say('Sharing supports between the teams', .5)
        found, groups = [], [g for g in itertools.combinations(carries, count) if set(fixed) <= set(g)]      # at most 20
        for group in groups:
            lists = [[(d, frozenset(k) | {c}, k) for d, k in ranks[c] if not set(k) & set(group)] for c in group]
            found += [(v, [dict(boss=None, carry=c, keys=x[2]) for c, x in zip(group, got)]) for v, got in share(lists, goal, effort=1000 // len(groups), wide=max(60, 500 // len(groups)))]
        if not found:
            raise UserError('Could not make these teams without sharing characters. Choose fewer teams, other on-field characters or a lower level.')
        plans, teams, error = [], [], None
        for _, plan in varied(sorted(found, key=lambda x: -x[0]), 24):
            used, trial = set(), [self.members([dict(key=k) for k in p['keys']] + [dict(key=p['carry'], carry=True)]) for p in plan]
            try:
                for only_limited in (True, False):
                    for ms in reversed(trial) if len(plans) % 2 else trial:
                        self.first_builds(ms, used, only_limited)
            except Limit as e:
                error = e
                continue
            plans.append(plan)
            teams.append(trial)
        if not plans:
            raise error
        fit = []
        for trial in teams:
            used = {a for ms in trial for m in ms for a in m.artifacts}
            fit += [(ms, self.carry_sets(ms[-1], used), self.st) for ms in trial]
        await self.fit_carries(fit, 'Testing sets in whole plans', .52, .56)
        cfgs, where, top = [], [], {}
        for i, trial in enumerate(teams):
            for j, ms in enumerate(trial):
                for perm in itertools.permutations(ms[:-1]):
                    cfgs.append(config([*perm, ms[-1]], self.st, 15))
                    where.append((i, j))
        for w, r in zip(where, await self.sims(cfgs, 'Comparing whole plans', .56, .6)):
            if not r.get('err'):
                top[w] = max(top.get(w, 0), r['dps'])
        quick = [[top.get((i, j), 1) * like(plans[i][j]['carry'], plans[i][j]['keys']) for j in range(count)] for i in range(len(plans))]
        # the two looks disagree at times, so the favourite of each is built completely, plus the runner-up of the second
        best, jobs = None, list(dict.fromkeys([0, *sorted(range(len(plans)), key=lambda i: -worth(quick[i], goal))]))[:3]
        for n, i in enumerate(jobs):
            order = sorted(range(count), key=lambda j: quick[i][j], reverse=goal == 'total')
            try:
                out = await self.build_teams(plans[i], order, weapons, .6 + .4 * n / len(jobs), .4 / len(jobs), f'Plan {n + 1} of {len(jobs)}, ')
            except Limit as e:
                error = e
                continue
            v = worth([t['dps'] * like(p['carry'], p['keys']) for p, t in zip(plans[i], out)], goal)
            if best is None or v > best[0]:
                best = (v, out)
        if best is None:
            raise error
        for t in best[1]:
            t['known'] = frozenset(c['key'] for c in t['chars']) in real
        return dict(teams=best[1], plans=len(plans))

    async def build_teams(self, plan, order, weapons, lo, span, label):
        """Fully optimise these teams in this order without using anything twice."""
        used, usedw, out = set(), set(), [None] * len(plan)
        spec = lambda p: [dict(key=k) for k in p['keys']] + [dict(key=p['carry'], carry=True)]
        for m, j in enumerate(order):
            later = set(used)
            for x in order[m + 1:]:          # pieces that later characters with limits cannot do without
                self.first_builds(self.members(spec(plan[x])), later, True)
            args = dict(weapons=weapons, lo=lo + span * m / len(plan), hi=lo + span * (m + 1) / len(plan), label=f'{label}team {m + 1} of {len(plan)}: ', thorough=False)
            t = out[j] = await self.optimise(spec(plan[j]), later, usedw, **args)
            used |= {a['id'] for c in t['chars'] for a in c['artifacts']}
            usedw |= set(t['usedWeapons'])
        return out

    async def proven_split(self, exclude=(), weapons=False):
        """Three verified teams, one per boss, with nobody used twice. Prefers teams you match exactly, then the best simulated margin."""
        rows, skip = self.proven()['bosses'], set(exclude)
        data = load_bosses()
        bosses = data['bosses']
        for rs in rows.values():          # Sucrose is in many clears; let another Anemo support stand in for her
            for r in list(rs):
                for k in ('KaedeharaKazuha', 'Venti', 'Jean', 'YumemizukiMizuki', 'Jahoda', 'Prune'):
                    names = {x['key'] for x in r['team']}
                    if 'Sucrose' in names and k not in names and k in self.r.chars and self.r.chars[k]['level'] >= 80:
                        sub = dict(key=k, name=GAME['chars'][k]['name'])
                        rs.append(dict(r, team=[sub if x['key'] == 'Sucrose' else x for x in r['team']],
                                       gaps=[f"{sub['name']} stands in for Sucrose, so this exact team is not a recorded clear", *r['gaps']]))
        lists = []
        for n, b in enumerate(bosses):
            rs = [r for r in rows.get(b['name'], []) if not {x['key'] for x in r['team']} & skip]
            st = self.against(b)
            cf = [config([self.quick_build(x['key'], x['key'] == r['carry']) for x in sorted(r['team'], key=lambda x: x['key'] == r['carry'])], st, 40) for r in rs]
            sims = await self.sims(cf, 'Checking verified teams against ' + b['name'], .1 * n, .1 * n + .1)
            found = []
            for r, s in zip(rs, sims):
                if s.get('err'):
                    continue
                keys = [x['key'] for x in r['team']]
                room = data['time_limit'] / boss_time(b, s['dps'] * carry_factor(r['carry'], keys), strengths(keys), data['play_factor'])[0]
                found.append((min(CAP, room) - .06 * len(r['gaps']) - (0 if r['tier'] == 'low' else .05), r, set(keys), room))
            lists.append(found)
        rows3 = [sorted(((v, k, r) for v, r, k, _ in rows), key=lambda x: -x[0]) for rows in lists]
        found = [(v, [dict(boss=i, carry=x[2]['carry'], keys=[y['key'] for y in x[2]['team'] if y['key'] != x[2]['carry']], gaps=x[2]['gaps']) for i, x in enumerate(abc)])
                 for v, abc in disjoint(rows3, 'bosses')]
        if not found:
            raise UserError('No three verified teams fit your roster without sharing a character. Use the whole-roster search instead.')
        found.sort(key=lambda x: -x[0])
        return await self.finish([p for _, p in varied(found, 16)], 'recorded', weapons)

    # ----- bosses
    def against(self, b):
        return Settings(self.st.ping, b['level'], b['resist'], b.get('res'), 100, 1, self.st.energy, quests=self.st.quests, off=self.st.off)

    async def bosses(self, spec):
        data = load_bosses()
        ms = self.members(spec)
        has = strengths([m.key for m in ms])
        cfgs = []
        for b in data['bosses']:
            s = self.against(b)
            cfgs.append(config(ms, s, 100))
        out = []
        for b, r in zip(data['bosses'], await self.sims(cfgs)):
            if r.get('err'):
                raise UserError(clean(r['err']))
            t, how, cycles, dps = boss_time(b, r['dps'] * carry_factor(next((m.key for m in ms if m.carry), ''), [m.key for m in ms]), has, data['play_factor'])
            lim = data['time_limit']
            seen = [c for c in load_clears()['bosses'].get(b['name'], []) if {x['key'] for x in c['team']} == {m.key for m in ms}]
            out.append(dict(name=b['name'], proven=seen[0]['tier'] if seen else None, hp=b['hp'], dps=dps, time=t, limit=lim, cycles=cycles, breaker=how, tip=b['tip'],
                            verdict='clears' if t < lim * .85 else 'close' if t < lim * 1.05 else 'too slow'))
        return out


def told(m):
    """The limits this build follows, in words."""
    x = m.limit
    return '; '.join([f"{n} at least {x[k]:g}%" for k, n in (('er', 'Energy Recharge'), ('cr', 'CRIT Rate')) if x.get(k)]
                     + ([' or '.join(GAME['sets'][s]['name'] for s in m.sets)] if m.sets else []) + (['main stats'] if x.get('mains') else []) + (['locked pieces'] if x.get('locks') else []))


def carry_factor(carry, keys):
    return next((CARRY[f'{carry}+{k}'] for k in keys if f'{carry}+{k}' in CARRY), CARRY.get(carry, 1))


def recorded(keys):
    runs = sorted((b for b in BENCH['runs'] if set(b['team']) == set(keys)), key=lambda b: b['dps'])
    return [dict(dps=b['dps'], cons=', '.join(f"{GAME['chars'][k]['name']} C{c}" for k, c in zip(b['team'], b['cons']))) for b in runs]


def strengths(keys):
    eles = {GAME['chars'][k]['ele'] for k in keys}
    stellar = len(set(keys) & STELLAR) >= 2 and {'cryo', 'electro'} <= eles
    return {'stellar': stellar, 'swirl': 'anemo' in eles and bool(eles & {'pyro', 'electro'}), 'any': True, **{e: True for e in eles}}


def boss_time(b, dps, has, factor):
    """Rough clear time: shield phases plus the time needed inside damage windows."""
    how, brk = next((w, t) for w, t in b['break_seconds'] if has.get(w))
    dps = max(1, dps * factor * b.get('burst_bonus', 1))
    need = b['hp'] * (1 - b['free_damage']) / dps
    cycles = max(1, math.ceil(need / b['window']))
    return need + cycles * brk, how, cycles, dps


CAP = 1.5       # beyond 80 of 120 seconds, extra speed no longer makes a fight more comfortable


def boss_room(b, dps, keys, carry, data):
    """How much time is left over: 1.0 is exactly on the limit, 1.2 is comfortable."""
    return min(CAP, data['time_limit'] / boss_time(b, dps * carry_factor(carry, keys), strengths(keys), data['play_factor'])[0])


def cleared(boss, keys, known):
    """A small preference for line-ups people have already cleared this boss with."""
    return .03 if frozenset(keys) in known.get(boss, ()) else 0


def comfort(rooms, goal='bosses'):
    """The tightest fight counts most, then the second tightest."""
    if goal == 'total':
        return sum(rooms)
    a, b, c = sorted(rooms)
    return a * 10 + b * 2 + c * .5


def typical(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else 1


def disjoint(lists, goal, wide=140):
    """Combinations of one team per list that share nobody, with their score."""
    out = []
    a_, b_, c_ = (x[:wide] for x in lists)
    for a in a_:
        for b in b_:
            if a[1] & b[1] or trav(a[1], b[1]):
                continue
            ab, hits = a[1] | b[1], 0
            for c in c_:
                if not (c[1] & ab or trav(c[1], ab)):
                    out.append((comfort([a[0], b[0], c[0]], goal), (a, b, c)))
                    hits += 1
                    if hits == 3:
                        break
    return sorted(out, key=lambda x: -x[0])[:400]


def worth(dps, goal):
    """What a set of teams is worth. 'even' compares in percentages: 10% more for one team counts the same whichever team gets it,
    so a character the simulator undervalues neither loses all supports nor takes them all."""
    if goal == 'total':
        return sum(dps) / 1e5
    if goal == 'weakest':
        return sum(d * w for d, w in zip(sorted(dps), (10, 2, .5, .1))) / 1e5
    return sum(math.log(max(d, 1)) for d in dps)


def share(lists, goal, want=400, effort=1000, wide=500):
    """Like disjoint, for any number of teams and without bosses. lists: rows of (dps, characters, ...), best first.
    First always continues with the beginning that could still become the best plan: what comes out is certainly the best, in
    order. With four teams that can take forever, so after that it keeps only the most promising beginnings at every step."""
    bits = {}
    mask = lambda ks: sum({bits.setdefault('Traveler' if k.startswith('Traveler') else k, 1 << len(bits)) for k in ks})
    rows = [[(x[0], mask(x[1]), x) for x in xs] for xs in lists]
    count = itertools.count(1)

    def grow(used, got):
        i, hits = len(got), 0
        for r in rows[i]:
            if r[1] & used:
                continue
            u = used | r[1]
            rest = [next((x[0] for x in later if not x[1] & u), None) for later in rows[i + 1:]]
            if None not in rest:
                yield -worth([x[0] for x in got] + [r[0], *rest], goal), next(count), u, (*got, r)
            hits += 1
            if hits == (3 if i == len(rows) - 1 else 400):
                break
    out, heap = [], [(0, 0, 0, ())]
    while heap and len(out) < want and effort:
        x = heapq.heappop(heap)
        if len(x[3]) == len(rows):
            out.append(x)
            continue
        effort -= 1
        for y in grow(*x[2:]):
            heapq.heappush(heap, y)
    if heap and len(out) < want:
        beam = heap
        for i in range(len(rows)):
            level = [x for x in beam if len(x[3]) > i]
            beam = heapq.nsmallest(wide, [x for x in beam if len(x[3]) == i])
            beam = level + [y for x in beam for y in grow(*x[2:])]
        out += heapq.nsmallest(want - len(out), beam)
    return [(-v, tuple(x for _, _, x in got)) for v, _, _, got in out]


def varied(found, n):
    """The best plans, without letting one team fill the whole list."""
    seen, out = {}, []
    for v, plan in found:
        keys = [(p['boss'], p['carry'], frozenset(p['keys'])) for p in plan]
        if any(seen.get(k, 0) >= max(4, n // 4) for k in keys):
            continue
        for k in keys:
            seen[k] = seen.get(k, 0) + 1
        out.append((v, plan))
        if len(out) == n:
            break
    return out


def trav(a, b):
    return any(k.startswith('Traveler') for k in a) and any(k.startswith('Traveler') for k in b)


def four(r, ids):
    n = {}
    for i in ids:
        s = r.artifacts[i].set
        n[s] = n.get(s, 0) + 1
    return next((k for k, v in n.items() if v >= 4), None)


def variants(rot):
    parts = [p.strip() for p in split_parts(rot)]
    out = []
    e = [p for p in parts if p.startswith('E')]
    q = [p for p in parts if p.startswith('Q')]
    if e and q:
        out += [' | '.join(e), ' | '.join(q + e)]
    if e and 'N' not in e[0] and '`' not in e[0]:
        out.append(' | '.join([e[0] + ' N1'] + e[1:] + q))
    return out


def clean(err):
    return 'The simulator could not play this: ' + ' '.join(err.split())[:240]


def load_clears():
    return json.load(open(os.path.join(HERE, 'data', 'clears.json'), encoding='utf-8'))


def load_bosses():
    return json.load(open(os.path.join(HERE, 'data', 'bosses.json'), encoding='utf-8'))
