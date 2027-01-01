"""Artifact advice: which pieces to level, which domain to farm, and which pieces nobody needs.

The simulator measures what each stat and each 4-piece set is worth to the team. Those measurements then judge thousands of
possible pieces, far more than could be simulated, and the best answers are simulated again at the end."""
import copy, math, random
from . import build
from .build import BASE_KEY, FOUR_CR, TEAM_SETS, TWO_PC, config, sheet
from .optimizer import UserError
from .roster import GAME, ROLL, SLOTS, Artifact, main_value

# The two 5-star sets of every artifact domain
DOMAINS = {
    'Midsummer Courtyard': ('ThunderingFury', 'Thundersoother'), 'Valley of Remembrance': ('ViridescentVenerer', 'MaidenBeloved'),
    'Hidden Palace of Zhou Formula': ('CrimsonWitchOfFlames', 'Lavawalker'), 'Domain of Guyun': ('ArchaicPetra', 'RetracingBolide'),
    'Clear Pool and Mountain Cavern': ('NoblesseOblige', 'BloodstainedChivalry'), 'Peak of Vindagnyr': ('BlizzardStrayer', 'HeartOfDepth'),
    'Ridge Watch': ('TenacityOfTheMillelith', 'PaleFlame'), 'Momiji-Dyed Court': ('EmblemOfSeveredFate', 'ShimenawasReminiscence'),
    'Slumbering Court': ('HuskOfOpulentDreams', 'OceanHuedClam'), 'The Lost Valley': ('VermillionHereafter', 'EchoesOfAnOffering'),
    'Spire of Solitary Enlightenment': ('DeepwoodMemories', 'GildedDreams'), 'City of Gold': ('DesertPavilionChronicle', 'FlowerOfParadiseLost'),
    'Molten Iron Fortress': ('NymphsDream', 'VourukashasGlow'), 'Denouement of Sin': ('MarechausseeHunter', 'GoldenTroupe'),
    'Waterfall Wen': ('SongOfDaysPast', 'NighttimeWhispersInTheEchoingWoods'), 'Faded Theater': ('FragmentOfHarmonicWhimsy', 'UnfinishedReverie'),
    'Sanctum of Rainbow Spirits': ('ScrollOfTheHeroOfCinderCity', 'ObsidianCodex'), 'Derelict Masonry Dock': ('LongNightsOath', 'FinaleOfTheDeepGalleries'),
    'Frostladen Machinery': ('NightOfTheSkysUnveiling', 'SilkenMoonsSerenade'), "Moonchild's Treasures": ('AubadeOfMorningstarAndMoon', 'ADayCarvedFromRisingWinds'),
    'Thorny Crown of the Mountain Wind': ('CelestialGift', 'DisenchantmentInDeepShadow'), 'Inverted Glacier': ('ScarletProof', 'HeartOfTheFurnace'),
    'Shadow-Tarnished Scars': ('EpochalAdvent', 'EmpyreanSojourn'),
}
ELE = {e + '_dmg_': 5 for e in ('anemo', 'cryo', 'dendro', 'electro', 'geo', 'hydro', 'pyro', 'physical')}
MAINS = {'flower': {'hp': 1}, 'plume': {'atk': 1}, 'sands': {'hp_': 26.68, 'atk_': 26.66, 'def_': 26.66, 'enerRech_': 10, 'eleMas': 10},
         'goblet': {'hp_': 19.25, 'atk_': 19.25, 'def_': 19, 'eleMas': 2.5, **ELE},
         'circlet': {'hp_': 22, 'atk_': 22, 'def_': 22, 'critRate_': 10, 'critDMG_': 10, 'heal_': 10, 'eleMas': 4}}
SUBS = {'hp': 6, 'atk': 6, 'def': 6, 'hp_': 4, 'atk_': 4, 'def_': 4, 'enerRech_': 4, 'eleMas': 4, 'critRate_': 3, 'critDMG_': 3}
NEW = .004       # a new piece has to win by more than the measurements can be wrong
RUNS = 63        # a week of Original Resin: 180 a day, 20 a run. A run gives at least one 5-star piece; the rare second one is not counted.


def pick(rnd, w):
    return rnd.choices(list(w), list(w.values()))[0]


def roll(rnd, k):
    return ROLL[k] * rnd.choice((.7, .8, .9, 1)) / .85


def grow(rnd, main, stats, subs, rolls):
    """Spend upgrade rolls at random. stats is changed in place."""
    subs = list(subs)
    while len(subs) < 4:
        k = pick(rnd, {k: w for k, w in SUBS.items() if k != main and k not in subs})
        subs.append(k)
        stats[k] = stats.get(k, 0) + roll(rnd, k)
        rolls -= 1
    for _ in range(rolls):
        k = rnd.choice(subs)
        stats[k] = stats.get(k, 0) + roll(rnd, k)
    return stats


def finished(rnd, a):
    """This 5-star piece at level 20, with random luck from here on."""
    s, rolls, subs = dict(a.stats), 5 - a.level // 4, [k for k, _ in a.subs]
    s[a.main] += main_value(a.main, 5, 20) - main_value(a.main, 5, a.level)
    if a.next and len(subs) < 4:           # the game already tells which substat comes fourth
        k, v = a.next
        s[k] = s.get(k, 0) + v
        subs, rolls = subs + [k], rolls - 1
    return grow(rnd, a.main, s, subs, rolls)


def drop(rnd, pair):
    """A random 5-star piece from a domain, already at level 20: (set, slot, main stat, stats)."""
    slot = rnd.choice(SLOTS)
    main = pick(rnd, MAINS[slot])
    return rnd.choice(pair), slot, main, grow(rnd, main, {main: main_value(main, 5, 20)}, [], 9 if rnd.random() < .2 else 8)


def piece(i, k, slot, main, stats):
    a = Artifact(i, dict(setKey=k, slotKey=slot, mainStatKey=main, level=20, rarity=5))
    a.stats = dict(stats)
    return a


def dressed(m, pieces):
    """The same character wearing exactly these pieces, owned or not."""
    n, r = copy.copy(m), copy.copy(m.roster)
    r.artifacts = {a.id: a for a in pieces}
    n.roster, n.artifacts = r, [a.id for a in pieces]
    return n


def steady(m, pieces):
    """The same, but Energy Recharge beyond what the character has now does nothing. The rotation was chosen for their present
    Energy Recharge, and with more of it bursts come at other moments, which can look like a loss. A player would keep the old timing."""
    n = dressed(m, pieces)
    extra = sheet(n, n.artifacts)['enerRech_'] - sheet(m, m.artifacts)['enerRech_']
    if extra > .005:
        a = copy.copy(pieces[0])
        a.stats = {**a.stats, 'enerRech_': a.stats.get('enerRech_', 0) - extra}
        n = dressed(m, [a, *pieces[1:]])
    return n


class Worth:
    """What stats and sets are worth to the team on one character, measured around the gear they have."""
    KEYS = ('hp_', 'atk_', 'def_', 'eleMas', 'enerRech_', 'dmg', 'critRate_', 'critDMG_')
    TRY = dict(hp_=.2, atk_=.2, def_=.25, eleMas=80, enerRech_=.16, dmg=.2, critRate_=.1, critDMG_=.2)

    def __init__(self, m, team):
        self.m, self.team, r = m, team, m.roster
        self.now = [r.artifacts[i] for i in m.artifacts]
        sc = build.Scorer(m, m.er)
        self.dmg, self.base = m.g['ele'] + '_dmg_' if sc.kind != 'ph' else 'physical_dmg_', sc.base
        count = [a.set for a in self.now]
        self.set = next((k for k in count if count.count(k) >= 4), None)
        taken = {k for n in team if n is not m for k in [build.r_set(r, n.artifacts)] if k in TEAM_SETS}
        want = list(m.sets or m.p['sets']) + ([] if m.carry or m.sets else ['NoblesseOblige', 'TenacityOfTheMillelith'])
        self.sets = [k for k in dict.fromkeys(want) if GAME['sets'][k]['sim'] and k not in taken and k != self.set]
        self.mains = {}
        for k in build.styles(m):
            for s, v in build.allowed_mains(m, k).items():
                self.mains.setdefault(s, set()).update(v)
        self.locks = m.limit.get('locks', {})
        t = sheet(m, m.artifacts)
        self.cr, self.cd, self.er = t['critRate_'], t['critDMG_'], t['enerRech_']
        self.ref = self.vec(self.total(self.now))

    def total(self, pieces):
        t = {}
        for a in pieces:
            for k, v in a.stats.items():
                t[k] = t.get(k, 0) + v
        return t

    def vec(self, t):
        g, b = t.get, self.base
        return (g('hp_', 0) + g('hp', 0) / b['hp'], g('atk_', 0) + g('atk', 0) / b['atk'], g('def_', 0) + g('def', 0) / b['def'], g('eleMas', 0), g('enerRech_', 0), g(self.dmg, 0), g('critRate_', 0), g('critDMG_', 0))

    # ----- measuring
    def tests(self):
        """[(what, the character as tested)]"""
        out = []
        for k, d in self.TRY.items():
            for sign in ((1, -1) if k == 'enerRech_' else (-1,) if k == 'critRate_' and self.cr + FOUR_CR.get(self.set, 0) > .9 else (1,)):
                a = copy.copy(self.now[0])
                key = self.dmg if k == 'dmg' else k
                a.stats = {**a.stats, key: a.stats.get(key, 0) + d * sign}
                out.append(((k, d * sign), dressed(self.m, [a] + self.now[1:])))
        for s in [*self.sets, None] if self.set else self.sets:
            new = []
            for n, a in enumerate(self.now):
                a = copy.copy(a)
                a.set = s if s and n < 4 else ('Adventurer', 'LuckyDog', 'Scholar', 'TravelingDoctor', 'TinyMiracle')[n]
                new.append(a)
            out.append((('set', s), dressed(self.m, new)))
        return out

    def learn(self, got):
        """got: {what: team damage compared with the team as it is}"""
        self.b, crit, model = {}, 0, 0
        for (k, d), x in got.items():
            if k in ('critRate_', 'critDMG_'):
                e = FOUR_CR.get(self.set, 0)
                f = lambda cr, cd: math.log(1 + max(0, min(1, cr + e)) * cd)
                crit += math.log(x) * (1 if d > 0 else -1)
                model += (f(self.cr + (d if k == 'critRate_' else 0), self.cd + (d if k == 'critDMG_' else 0)) - f(self.cr, self.cd)) * (1 if d > 0 else -1)
            elif k != 'set':
                self.b[k, d > 0] = (x - 1) / d if abs(x - 1) > .003 else 0         # less than that is noise
        self.crit = max(0, min(1, crit / model)) if model > 0 else 0
        self.f = {self.set: 0.0}
        for (k, s), x in got.items():
            if k == 'set':
                self.f[s] = math.log(x)
        up = [max(0, self.b.get((k, True), 0)) for k in self.KEYS[:6]]
        self.up, self.less = up, max(0, self.b.get(('enerRech_', False), 0))
        cr = min(.95, self.cr + FOUR_CR.get(self.set, 0))
        self.slope = (*up[:4], max(up[4], self.less * .5), up[5], self.crit * self.cd / (1 + cr * self.cd), self.crit * cr / (1 + cr * self.cd))

    def wanted(self):
        """What one average substat roll adds to the team's damage, best first."""
        one = dict(zip(self.KEYS, self.slope))
        rolls = {k: one[k] * ROLL[k] for k in self.KEYS if k != 'dmg'}
        return [dict(stat=k, gain=v) for k, v in sorted(rolls.items(), key=lambda x: -x[1]) if v >= .001]

    # ----- judging
    fresh = ()

    def value(self, vecs, sets):
        """Logarithm of the team's damage with these pieces, compared with now."""
        s4 = next((k for k in sets[:2] if sets.count(k) >= 4), None)
        v, r = [sum(x) for x in zip(*vecs)], self.ref
        out = v[8]
        if not s4:
            for k in set(sets):
                if sets.count(k) >= 2 and k in TWO_PC:
                    v = [a + b for a, b in zip(v, (*self.vec(TWO_PC[k]), 0))]
        out += self.f.get(s4, self.f.get(None, 0))
        for i, b in enumerate(self.up):
            d = v[i] - r[i]
            if i == 4 and d < 0:
                b = self.less
            if b and d:
                out += math.log(max(.1, 1 + b * d))
        e, x = FOUR_CR.get(s4, 0), self.m.limit
        cr, cd = self.cr + v[6] - r[6], self.cd + v[7] - r[7]
        out += self.crit * (math.log(1 + min(1, cr + e) * cd) - math.log(1 + min(1, self.cr + e) * self.cd))
        if x.get('er') and self.er + v[4] - r[4] < x['er'] / 100 - 1e-6 or x.get('cr') and cr < x['cr'] / 100 - 1e-6:
            out -= 5
        return out

    def entry(self, a):
        """A piece in the form the search needs, or None if this character cannot use it."""
        if a.slot in self.mains and a.main not in self.mains[a.slot] or a.slot in self.locks and self.locks[a.slot] != a.id:
            return None
        v = self.vec(a.stats)
        # The simulator already chose between the pieces they own, so moving those needs a clear reason, such as completing a set.
        v = (*v, 0 if a.id in self.m.artifacts else -NEW if a.id in self.fresh else -.03)
        return sum(x * y for x, y in zip(v, self.slope)) + v[8], a.set, v, a

    def shelf(self, pieces):
        """Shortlists per slot and set, best first."""
        out = {}
        for e in sorted((e for e in map(self.entry, pieces) if e), key=lambda e: -e[0]):
            s = e[3].slot
            for k in (e[1], None):
                if k in self.f or k is None:
                    x = out.setdefault((s, k), [])
                    if len(x) < 5:
                        x.append(e)
        return out

    def gain(self, x, zero):
        """How much better build x is than zero, without the handicap for new pieces."""
        more = lambda y: y[0] + NEW * sum(a.id in self.fresh for a in y[1])
        return more(x) - more(zero)

    def best(self, shelf, extra=()):
        """The best five pieces: (value, pieces). extra: new pieces, in the form entry() gives."""
        new = {}
        for e in extra:
            new.setdefault(e[3].slot, []).append(e)

        def at(s, k):
            x = shelf.get((s, k), [])
            y = [e for e in new.get(s, ()) if k is None or e[1] == k]
            return sorted(x + y, key=lambda e: -e[0])[:5] if y else x
        top = None
        for k in self.f:
            if self.m.limit.get('sets') and k not in self.m.limit['sets']:
                continue
            any_, on = [at(s, None) for s in SLOTS], [at(s, k) for s in SLOTS] if k else None
            if not all(any_):
                continue
            starts = []
            if k:
                for o in range(5):
                    if all(on[i] for i in range(5) if i != o):
                        starts.append([any_[i] if i == o else on[i] for i in range(5)])
                starts.sort(key=lambda w: -sum(x[0][0] for x in w))
                starts = starts[:2]
            else:
                starts = [any_]
            for w in starts:
                now = [x[0] for x in w]
                val = self.value([e[2] for e in now], [e[1] for e in now])
                for i in range(5):
                    for e in w[i][1:]:
                        t = now[:i] + [e] + now[i + 1:]
                        x = self.value([e[2] for e in t], [e[1] for e in t])
                        if x > val:
                            val, now = x, t
                if top is None or val > top[0]:
                    top = val, now
        return top and (top[0], [e[3] for e in top[1]])


async def advise(o, spec, weeks=30, luck=150):
    """Which pieces to level and where to farm for one team."""
    res = await o.optimise(spec, hi=.5)
    ms, rnd, r = o.members(res['spec']), random.Random(1), o.r
    wear = {i: m.key for m in ms for i in m.artifacts}
    ws = [Worth(m, ms) for m in ms if len(m.artifacts) == 5]
    if not ws:
        raise UserError('You need at least one piece for every slot first.')
    cfg = lambda w, n, it=400: config([n if x is w.m else x for x in ms], o.st, it)
    todo = [(w, k, n) for w in ws for k, n in w.tests()]
    rs = await o.sims([config(ms, o.st, 3000)] + [cfg(w, n) for w, _, n in todo], 'Measuring what each stat and set is worth', .5, .75)
    base = rs[0]['dps']
    for w in ws:
        w.learn({k: max(.05, x['dps'] / base) for (v, k, _), x in zip(todo, rs[1:]) if v is w and not x.get('err')})
        w.pool = [a for a in r.artifacts.values() if wear.get(a.id, w.m.key) == w.m.key and a.id not in w.m.avoid]
        w.have = w.shelf(w.pool)
        w.zero = w.best(w.have) or (0, w.now)

    for w in ws:
        w.fresh = {a.id for a in r.every.values() if a.level < 20} | set(range(-RUNS * 4, 0))      # pieces being judged now
    # ----- pieces to level
    o.say('Judging pieces that are not level 20', .76)
    found, low = [], [a for a in r.every.values() if a.level < 20 and GAME['sets'][a.set]['sim']]
    for w in ws:
        rough = []
        for a in low:
            if wear.get(a.id, w.m.key) != w.m.key or a.id in w.m.avoid or not w.entry(a):
                continue
            good = a.levelled()
            x = w.best(w.have, [w.entry(good)])
            if x:
                rough.append((x[0] - w.zero[0] + .3 * (w.entry(good)[0] if a.set in w.f else 0) * .05, a))
        for _, a in sorted(rough, key=lambda x: -x[0])[:25]:
            runs = []
            for _ in range(luck):
                b = piece(a.id, a.set, a.slot, a.main, finished(rnd, a))
                x = w.best(w.have, [w.entry(b)])
                runs.append((math.exp(w.gain(x, w.zero)) - 1, x[1], b))
            wins = sorted((x for x in runs if any(p is x[2] for p in x[1]) and build.meets(dressed(w.m, x[1]), [p.id for p in x[1]])), key=lambda x: x[0])
            if wins:
                found.append(dict(w=w, a=a, mean=sum(x[0] for x in wins) / luck, chance=len(wins) / luck, good=wins[len(wins) // 2]))
    found.sort(key=lambda x: -x['mean'])
    seen, level = set(), []
    for x in found:
        same = sum(y['w'] is x['w'] and y['a'].slot == x['a'].slot for y in level)       # a few to choose from is enough
        if x['a'].id not in seen and x['mean'] > .0005 and same < 3:
            seen.add(x['a'].id)
            level.append(x)
    level = level[:12]

    # ----- domains, counting the best of those pieces as levelled with average luck
    extra = {w: [e for x in level if x['w'] is w for e in [w.entry(x['a'].levelled())] if e] for w in ws}
    for w in ws:
        w.then = w.shelf(w.pool + [e[3] for e in extra[w] if e[3].id not in {a.id for a in w.pool}])
        w.zero2 = w.best(w.then) or w.zero
    def season(pair, runs, times):
        """Farm one domain this long, many times over. Returns [(gain, [(gain of this character, character, pieces)])], worst first."""
        tries = []
        for _ in range(times):
            new = [piece(-1 - i, *drop(rnd, pair)) for i in range(runs)]
            got, free, left = [], {a.id for a in new}, list(ws)
            fit = {w: [e for e in map(w.entry, new) if e] for w in ws}
            while left:            # a new piece goes to whoever gains most from it
                x = max(((w.gain(b, w.zero2) if b[0] > w.zero2[0] + 1e-9 else 0, n, w, b[1]) for n, w in enumerate(left) for b in [w.best(w.then, [e for e in fit[w] if e[3].id in free])] if b), key=lambda x: x[:2], default=None)
                if not x or x[0] <= 0:
                    break
                got.append((x[0], x[2], x[3]))
                free -= {a.id for a in x[3]}
                left.remove(x[2])
            tries.append((sum(x[0] for x in got), got))
        return sorted(tries, key=lambda x: x[0])
    mean = lambda tries: math.exp(sum(x[0] for x in tries) / len(tries)) - 1
    farm = []
    for n, (name, pair) in enumerate(DOMAINS.items()):
        o.say('Farming every domain for a week, many times over', .78 + .06 * n / len(DOMAINS))
        if o.stop():
            break
        farm.append((mean(season(pair, RUNS, weeks)), name, pair))
    best, farm = sorted(farm, reverse=True)[:6], []
    for n, (_, name, pair) in enumerate(best):
        o.say('A closer look at the best domains', .84 + .06 * n / len(best))
        t, far = season(pair, RUNS, weeks * 3), season(pair, RUNS * 4, weeks // 2)
        good = [x for x in t if x[1]]
        if good:
            farm.append(dict(name=name, sets=pair, mean=mean(t), month=mean(far), lucky=[good[len(good) * i // 4] for i in (1, 2, 3)],
                             who={w: sum(any(y[1] is w for y in x[1]) for x in far) / len(far) for w in ws}))

    # ----- the simulator has the last word on the best answers
    after = {w: w.zero2[1] for w in ws}
    at = {w.m.key: w for w in ws}
    swap = lambda put: [config([wear(m, put[at[m.key]]) if at.get(m.key) in put else m for m in ms], o.st, 1200) for wear in (dressed, steady)]
    puts = [{x['w']: x['good'][1]} for x in level] + [after] + [{**after, **{w: p for _, w, p in y[1]}} for x in farm for y in x['lucky']]
    rs = await o.sims([c for p in puts for c in swap(p)], 'Checking the best answers in the simulator', .9, 1)
    gain = [max(0 if x.get('err') else x['dps'] for x in rs[2 * i:2 * i + 2]) / base - 1 for i in range(len(puts))]
    n = len(level)
    out = [dict(key=x['w'].m.key, name=x['w'].m.g['name'], ele=x['w'].m.g['ele'], piece=x['a'].show(), chance=x['chance'], mean=x['mean'], good=g, model=x['good'][0], sets=build.describe(dressed(x['w'].m, x['good'][1]).roster, [a.id for a in x['good'][1]]),
                worn=next((p.show() for p in x['w'].now if p.slot == x['a'].slot), None)) for x, g in zip(level, gain)]
    for x in out:            # the average gain follows what the simulator found for the typical good outcome
        x['expect'] = x['mean'] * max(0, min(1.5, x['good'] / x['model']))
    out = sorted((x for x in out if x['good'] > .004 and x['expect'] >= .001), key=lambda x: -x['expect'])
    then, places = 1 + gain[n], []
    for i, x in enumerate(farm):         # how much of the estimate the simulator confirms, from three farming weeks
        real = sum((1 + g) / then - 1 for g in gain[n + 1 + 3 * i:n + 4 + 3 * i]) / sum(math.exp(y[0]) - 1 for y in x['lucky'])
        real = max(0, min(1.5, real))
        worn = {build.r_set(dressed(w.m, p).roster, [a.id for a in p]) for y in x['lucky'] for _, w, p in y[1]}
        places.append(dict(name=x['name'], sets=[dict(key=k, name=GAME['sets'][k]['name'], used=k in worn) for k in x['sets']], week=x['mean'] * real, month=x['month'] * real,
                           who=[dict(key=w.m.key, name=w.m.g['name'], ele=w.m.g['ele'], share=v) for w, v in sorted(x['who'].items(), key=lambda y: -y[1]) if v >= .15]))
    stats = [dict(key=w.m.key, name=w.m.g['name'], ele=w.m.g['ele'], worth=w.wanted()) for w in ws]
    return dict(teams=[res], level=out, domains=sorted((x for x in places if x['month'] > .003), key=lambda x: -x['month']), stats=stats, runs=RUNS, unlevelled=len(low))


def clean(r, limits=None, never=()):
    """5-star pieces that none of this account's characters would miss, even if levelling them went very well.
    Judged with the quick score, without simulating."""
    from .build import Member, PROFILES, Scorer, allowed_mains, styles
    judged = [a for a in r.every.values() if GAME['sets'][a.set]['sim']]
    by = {s: [a for a in judged if a.slot == s] for s in SLOTS}
    usual = {x  for k in r.chars if k in PROFILES for x in PROFILES[k]['sets']}
    rest = {a.set for a in judged} - usual       # no usual wearer is known for these, so they are judged for everybody
    keep = set()
    locked = {i for x in (limits or {}).values() for i in x.get('locks', {}).values()}
    for k in r.chars:
        if not GAME['chars'][k]['sim']:
            continue
        for carry in (True, False):
            if not PROFILES[k]['carry' if carry else 'support']:
                continue
            m = Member(r, k, carry=carry)
            m.limit = {a: b for a, b in (limits or {}).get(k, {}).items() if a == 'mains'}
            sets = set(m.p['sets']) | set((limits or {}).get(k, {}).get('sets') or [])
            if not carry:
                sets |= {'NoblesseOblige', 'TenacityOfTheMillelith'}
            for kind in styles(m):
                mains, sc = allowed_mains(m, kind), Scorer(m, m.er, kind)
                ref = {'atk_': .25, 'enerRech_': .25, 'critRate_': .35, 'critDMG_': .7}
                for x in m.p['scale']:
                    ref[BASE_KEY.get(x, 'eleMas')] = .4 if x != 'em' else 200
                start = sc(ref)
                one = {s: sc({**ref, s: ref.get(s, 0) + ROLL[s]}) / start - 1 for s in ROLL}
                for s in SLOTS:
                    fit = [a for a in by[s] if s not in mains or a.main in mains[s]]
                    if not fit:
                        continue
                    full = {a.main: sc({**ref, a.main: ref.get(a.main, 0) + main_value(a.main, 5, 20)}) / start - 1 for a in fit}
                    now, hope = {}, {}
                    for a in fit:
                        subs = [*a.subs, *([a.next] if a.next else [])]
                        v = full[a.main] + sum(one.get(x, 0) * (y / 100 if x.endswith('_') else y) / ROLL[x] for x, y in subs)
                        if a.level >= 20:
                            now[a.id] = v
                        else:        # very good luck: two thirds of the rolls in the best substat, the rest in the second best
                            n, top = 5 - a.level // 4 - (1 if a.next else 0), sorted((one.get(x, 0) for x, _ in subs), reverse=True) + [0, 0]
                            hope[a.id] = v + n * (top[0] * 2 + top[1]) / 3
                    for own in [*(sets | rest), None]:
                        mine = [a for a in fit if own is None or a.set == own]
                        bar = sorted((now[a.id] for a in mine if a.id in now), reverse=True)
                        need = bar[2] if len(bar) > 2 else -1           # three good ones of a kind are enough for any one character
                        for score, least in ((now, -2), (hope, need)):       # the best five per main stat, levelled and not
                            seen = {}
                            for a in sorted((a for a in mine if score.get(a.id, -3) >= least), key=lambda a: -score[a.id]):
                                seen[a.main] = seen.get(a.main, 0) + 1
                                if seen[a.main] <= 5:
                                    keep.add(a.id)
    other = len(r.every) - len(judged)
    gone = sorted((a for a in judged if a.id not in keep and not a.location and a.id not in locked), key=lambda a: (a.lock, -a.level, GAME['sets'][a.set]['name'], SLOTS.index(a.slot)))
    return dict(total=len(r.every), worn=sum(bool(a.location) for a in r.every.values()), other=other,
                go=[dict(a.show(), lock=a.lock) for a in gone])
