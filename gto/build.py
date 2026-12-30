"""Turns a team into a simulator config, and picks artifacts from the ones you own."""
import itertools, json, os
from . import profiles
from .roster import GAME, HERE, PCT, SIM, SLOTS

PROFILES = profiles.load()
_mine = os.path.join(HERE, 'data', 'my_profiles.json')
if os.path.exists(_mine):
    for k, v in json.load(open(_mine, encoding='utf-8')).items():
        if k in PROFILES:
            PROFILES[k].update({'alts': []} if 'carry' in v else {})
            PROFILES[k].update(v)

TWO_PC = {  # 2-piece bonuses that the quick score understands
    'GladiatorsFinale': {'atk_': .18}, 'ShimenawasReminiscence': {'atk_': .18}, 'EchoesOfAnOffering': {'atk_': .18}, 'VermillionHereafter': {'atk_': .18},
    'NighttimeWhispersInTheEchoingWoods': {'atk_': .18}, 'FragmentOfHarmonicWhimsy': {'atk_': .18}, 'UnfinishedReverie': {'atk_': .18},
    'DisenchantmentInDeepShadow': {'atk_': .18}, 'EpochalAdvent': {'atk_': .18}, 'ADayCarvedFromRisingWinds': {'atk_': .18},
    'WanderersTroupe': {'eleMas': 80}, 'GildedDreams': {'eleMas': 80}, 'FlowerOfParadiseLost': {'eleMas': 80}, 'Instructor': {'eleMas': 80},
    'AubadeOfMorningstarAndMoon': {'eleMas': 80}, 'NightOfTheSkysUnveiling': {'eleMas': 80},
    'EmblemOfSeveredFate': {'enerRech_': .2}, 'TheExile': {'enerRech_': .2}, 'SilkenMoonsSerenade': {'enerRech_': .2},
    'TenacityOfTheMillelith': {'hp_': .2}, 'VourukashasGlow': {'hp_': .2}, 'HuskOfOpulentDreams': {'def_': .3},
    'CrimsonWitchOfFlames': {'pyro_dmg_': .15}, 'HeartOfDepth': {'hydro_dmg_': .15}, 'NymphsDream': {'hydro_dmg_': .15}, 'BlizzardStrayer': {'cryo_dmg_': .15},
    'FinaleOfTheDeepGalleries': {'cryo_dmg_': .15}, 'ThunderingFury': {'electro_dmg_': .15}, 'ViridescentVenerer': {'anemo_dmg_': .15},
    'DesertPavilionChronicle': {'anemo_dmg_': .15}, 'ArchaicPetra': {'geo_dmg_': .15}, 'DeepwoodMemories': {'dendro_dmg_': .15},
    'PaleFlame': {'physical_dmg_': .25}, 'BloodstainedChivalry': {'physical_dmg_': .25}, 'GoldenTroupe': {'atk_': .12}, 'MarechausseeHunter': {'atk_': .08},
}
FOUR_CR = {'MarechausseeHunter': .3, 'BlizzardStrayer': .3, 'ObsidianCodex': .4, 'EpochalAdvent': .3, 'NightOfTheSkysUnveiling': .2,
           'EmblemOfSeveredFate': 0}
# four-piece effects that reach the whole team and do not stack when two characters wear the same set
TEAM_SETS = {'NoblesseOblige', 'TenacityOfTheMillelith', 'Instructor', 'ScrollOfTheHeroOfCinderCity', 'HeartOfTheFurnace', 'ViridescentVenerer',
             'DeepwoodMemories', 'SilkenMoonsSerenade', 'AubadeOfMorningstarAndMoon', 'ArchaicPetra', 'SongOfDaysPast'}
ER_SETS = {k: v['enerRech_'] for k, v in TWO_PC.items() if 'enerRech_' in v}      # these show on the character screen
BASE_KEY = {'atk': 'atk_', 'hp': 'hp_', 'def': 'def_'}


class Member:
    """One character in a team: which weapon, which artifacts, how they are played."""

    def __init__(self, roster, key, weapon=None, artifacts=None, carry=False, sets=None, rotation=None):
        self.roster, self.key, self.carry = roster, key, carry
        self.c, self.g, self.p = roster.chars[key], GAME['chars'][key], PROFILES[key]
        self.weapon = roster.weapon_by_id(weapon if weapon is not None else self.c['weapon']) or self._fallback()
        self.artifacts = list(artifacts or [])
        self.sets = sets or []
        self.rotation = rotation
        self.asif = {}           # what-if level, constellation and talents
        self.limit, self.avoid = {}, set()       # the player's own rules for this character, and pieces it may not take

    @property
    def er(self):
        return self.limit.get('er') or self.p['er']

    def _fallback(self):
        ws = self.roster.usable_weapons(self.key, 1)
        return ws[0] if ws else None

    @property
    def script(self):
        if self.rotation:
            return self.rotation
        a, b = (self.p['carry'], self.p['support']) if self.carry else (self.p['support'], self.p['carry'])
        return a or b

    def lines(self, off=()):
        s, c, w = self.g['sim'], self.c, self.weapon
        cap = 90 if c['cap'] <= 90 else c['cap']
        t = c['talent']
        out = [f"{s} char lvl={c['level']}/{max(c['cap'], 20) if c['cap'] <= 90 else cap} cons={c['cons']} talent={t.get('auto', 1)},{t.get('skill', 1)},{t.get('burst', 1)};"]
        gw = GAME['weapons'][w['key']] if w else None
        if gw and gw['sim']:
            lv = w.get('level', 1)
            wc = [20, 40, 50, 60, 70, 80, 90][min(w.get('ascension', 0), 6)]
            out.append(f"{s} add weapon=\"{gw['sim']}\" refine={w.get('refinement', 1)} lvl={lv}/{max(wc, lv)};")
        else:
            out.append(f"{s} add weapon=\"{ {'sword': 'dullblade', 'claymore': 'wastergreatsword', 'polearm': 'beginnersprotector', 'catalyst': 'apprenticesnotes', 'bow': 'huntersbow'}[self.g['weapon']]}\" refine=1 lvl=1/20;")
        count, tot = {}, {}
        for i in self.artifacts:
            a = self.roster.artifacts[i]
            count[a.set] = count.get(a.set, 0) + 1
            for k, v in a.stats.items():
                tot[k] = tot.get(k, 0) + v
        for k, n in count.items():
            if n >= 2 and GAME['sets'][k]['sim']:
                n = 2 if k in off else n
                out.append(f"{s} add set=\"{GAME['sets'][k]['sim']}\" count={n};")
        if tot:
            out.append(f'{s} add stats ' + ' '.join(f'{SIM[k]}={v:.4f}' for k, v in tot.items() if k in SIM) + ';')
        return out


CAPS = (20, 40, 50, 60, 70, 80, 90, 100)


def as_if(c, x):
    """A character with other levels than they have now. x: level, cons, auto, skill, burst."""
    c = dict(c, talent=dict(c['talent']))
    if x.get('level') is not None:
        c['level'] = x['level']
        c['cap'] = c['cap'] if x['level'] <= c['cap'] <= 90 else next(v for v in CAPS if v >= x['level'])
    if x.get('cons') is not None:
        c['cons'] = x['cons']
    c['talent'].update({k: x[k] for k in ('auto', 'skill', 'burst') if x.get(k) is not None})
    return c


def changes(old, new):
    """The differences between two versions of a character, in words."""
    out = [f"level {old['level']} to {new['level']}"] if old['level'] != new['level'] else []
    out += [f"C{old['cons']} to C{new['cons']}"] if old['cons'] != new['cons'] else []
    return ', '.join(out + [f"{n} {old['talent'].get(k, 1)} to {new['talent'].get(k, 1)}" for k, n in (('auto', 'normal attack'), ('skill', 'skill'), ('burst', 'burst'))
                            if old['talent'].get(k, 1) != new['talent'].get(k, 1)])


class Settings:
    def __init__(self, ping=80, level=100, resist=.1, res=None, duration=100, targets=1, energy=True, start=0, quests=True, off=()):
        self.ping, self.level, self.resist, self.res = ping, level, resist, res or {}
        self.duration, self.targets, self.energy = duration, targets, energy
        self.off = set(off)      # sets whose 4-piece effect should not count
        self.quests = quests     # upgrades from character quests, for example Yae Miko's and Qiqi's
        self.start = start        # energy everyone begins with: Stygian Onslaught starts at zero, the simulator's own default is full


def config(members, st, it=60, script=None):
    """The carry must be last in the rotation; everyone else is refreshed whenever their skill or burst is back."""
    lag = round(st.ping / 1000 * 60)              # frames
    o = [f'options iteration={it} duration={st.duration} swap_delay={12 + lag} skill_delay={lag} burst_delay={lag};']
    res = ' '.join(f'{k}={v}' for k, v in st.res.items())
    spots = [(0, 2.4), (1.5, 2.4), (-1.5, 2.4), (0, 3.6), (1.5, 3.6)]
    for i in range(st.targets):
        o.append(f'target lvl={st.level} resist={st.resist} {res} pos={spots[i % 5][0]},{spots[i % 5][1]} radius=1.5;')
    if st.energy:
        o.append('energy every interval=480,720 amount=1;')
    extra = ([] if st.start is None else [f'start_energy={st.start}']) + ([] if st.quests else ['revelation=0'])
    for m in members:
        first, *rest = m.lines(st.off)
        o += [first.replace(';', f" +params=[{','.join(extra)}];") if extra else first, *rest]
    order = [m for m in members if not m.carry] + [m for m in members if m.carry]
    o.append(f"active {(order[-1] if '>>' in order[-1].script else order[0]).g['sim']};")
    return '\n'.join(o) + '\n' + (script or team_script(members))


def team_script(members):
    order = [m for m in members if not m.carry] + [m for m in members if m.carry]
    pre, main = '', []
    for m in order:
        rot = m.script
        if '>>' in rot:
            a, rot = rot.split('>>', 1)
            pre += f"  # {m.g['name']} opener\n" + profiles.to_gcsl(m.g['sim'], a)
        main.append(f"  # {m.g['name']}\n" + profiles.to_gcsl(m.g['sim'], rot))
    body = pre + ''.join(main)
    last = order[-1].g['sim']
    return f'while 1 {{\n  let start = f();\n{body}  if f() == start {{ {last} attack; }}\n}}\n'


# ---------- artifact picking ----------

def allowed_mains(m, kind=None):
    return {**usual_mains(m, kind), **{s: set(v) for s, v in m.limit.get('mains', {}).items()}}


def usual_mains(m, kind=None):
    p, ele = dict(m.p, kind=kind or m.p['kind']), m.g['ele']
    sc = [x for x in p['scale']]
    base = [BASE_KEY[x] for x in sc if x in BASE_KEY] + (['eleMas'] if 'em' in sc else [])
    if p['kind'] == '-':
        core = base + ['enerRech_', 'hp_']
        return {'sands': set(core), 'goblet': set(base + ['hp_']), 'circlet': set(core + ['critRate_', 'heal_'])}
    dmg = [] if p['kind'] == 'rx' else (['physical_dmg_'] if p['kind'] == 'ph' else [ele + '_dmg_'])
    return {'sands': set(base + ['enerRech_', 'eleMas']), 'goblet': set(base + dmg + ['eleMas']), 'circlet': set(base + ['critRate_', 'critDMG_'])}


class Scorer:
    """Fast estimate of how good a set of stats is for one character. The simulator has the final word."""

    def __init__(self, m, er, kind=None):
        g, w = m.g, m.weapon
        lv = '90' if m.c['level'] > 80 else '80' if m.c['level'] > 70 else '70'
        self.m, self.er, p = m, er / 100, m.p
        gw = GAME['weapons'][w['key']] if w else {'base': {'70': 100}, 'sub': None}
        wl = str(min(90, max(70, (w or {}).get('level', 70) // 10 * 10)))
        self.base = {'atk': g['base']['atk'][lv] + gw['base'].get(wl, 300), 'hp': g['base']['hp'][lv], 'def': g['base']['def'][lv]}
        self.fixed = {'critRate_': .05, 'critDMG_': .5, 'enerRech_': 1.0}
        for k, v in list(g['asc'].items()) + ([tuple(gw['sub'])] if gw['sub'] else []):
            self.fixed[k] = self.fixed.get(k, 0) + v
        self.kind = kind or p['kind']
        self.scale = p['scale']
        self.dmg = {'el': g['ele'] + '_dmg_', 'ph': 'physical_dmg_'}.get(self.kind)
        self.extra_cr = 0
        self.min_er, self.min_cr = m.limit.get('er', 0) / 100, m.limit.get('cr', 0) / 100
        self.tight, self.hard = bool(self.min_er or self.min_cr), False

        self.weights = {}
        for i, x in enumerate(self.scale):
            w = 1 if i == 0 else .25
            if x == 'em':
                self.weights['eleMas'] = self.weights.get('eleMas', 0) + w / (450 if i == 0 else 900)
            else:
                k = BASE_KEY[x]
                self.weights[k] = self.weights.get(k, 0) + w
                self.weights[x] = self.weights.get(x, 0) + w / self.base[x]
        self.start = self.vec(self.fixed)
        self.start = (self.start[0] + sum((1 if i == 0 else .25) * (1 + (600 / self.base['atk'] if x == 'atk' else 0)) for i, x in enumerate(self.scale)), *self.start[1:])

    def vec(self, stats):
        """Boil stats down to: scaling, EM, CRIT Rate, CRIT DMG, Energy Recharge, DMG bonus."""
        w, g = self.weights, stats.get
        return (sum(w[k] * v for k, v in stats.items() if k in w), g('eleMas', 0), g('critRate_', 0), g('critDMG_', 0), g('enerRech_', 0), g(self.dmg, 0) if self.dmg else 0)

    def __call__(self, t):
        return self.score(self.vec(t))

    def score(self, x):
        b = self.start
        s, em, cr, cd, er, dm = x[0] + b[0], x[1] + b[1], x[2] + b[2], x[3] + b[3], x[4] + b[4], x[5] + b[5]
        k = self.kind
        if k == '-':
            v = s * (1 + .15 * (cr if cr < 1 else 1))
        else:
            cr += self.extra_cr
            v = s * (1 + (cr if cr < 1 else 1) * cd)
            v *= 1 + 6 * em / (em + 2000) if k == 'rx' else 1.4 + dm
        if er < self.er:
            v *= max(.15, 1 - 1.6 * (self.er - er))
        if self.hard:
            miss = max(0, self.min_er - er) + max(0, self.min_cr - x[2] - b[2])
            if miss > 1e-6:
                v *= .001 / (1 + 10 * miss)
        return v


def styles(m):
    """How a character's pieces may be judged: by own damage, and for anyone off-field also by the stat their support scales with."""
    k = m.p['kind']
    return [k] if m.carry or k == '-' else [k, '-']


def candidates(m, used=(), er_steps=(0, 20), kinds=None, worn=()):
    """Good builds for one character: one per set, energy target and style. Returns [(label, [artifact ids], score)].
    Which of them is best for the team is decided by the simulator, not here."""
    r, used = m.roster, set(used) | m.avoid
    limited, locks = bool(m.limit), m.limit.get('locks', {})
    want = list(m.sets or m.p['sets'])
    if not m.carry and not m.sets:       # any off-field character may be better off with a team set
        want += [s for s in ('NoblesseOblige', 'TenacityOfTheMillelith') if s not in want]
    if not m.sets:                       # a team set only counts once
        want = [s for s in want if not (s in TEAM_SETS and s in worn)]
    elif len(want) > 1:
        want = [s for s in want if not (s in TEAM_SETS and s in worn)] or want
    out, seen = [], set()
    for kind in kinds or [m.p['kind']]:
        mains = allowed_mains(m, kind)
        pool = {s: [a for a in r.artifacts.values() if a.slot == s and a.id not in used and (s not in mains or a.main in mains[s])] for s in SLOTS}
        for s in SLOTS:
            if s in locks:
                pool[s] = [r.artifacts[locks[s]]]
            elif not pool[s] and s not in m.limit.get('mains', {}):
                pool[s] = [a for a in r.artifacts.values() if a.slot == s and a.id not in used]
        ref = {'atk_': .25, 'enerRech_': .25, 'critRate_': .35, 'critDMG_': .7}
        for x in m.p['scale']:
            ref[BASE_KEY.get(x, 'eleMas')] = .4 if x != 'em' else 200
        for step in er_steps:
            sc = Scorer(m, m.er + step, kind)

            def solo(a):
                t = dict(ref)
                for k, v in a.stats.items():
                    t[k] = t.get(k, 0) + v
                return sc(t)
            ranked = {s: [a for _, a in sorted(((solo(a), a) for a in v), key=lambda x: -x[0])] for s, v in pool.items()}
            top = lambda v, n: v[:n]
            if sc.tight:         # pieces that help reach a minimum must be on the shortlist too
                keys = [k for k, x in (('enerRech_', sc.min_er), ('critRate_', sc.min_cr)) if x]
                top = lambda v, n: list(dict.fromkeys(v[:n] + [a for k in keys for a in sorted(v, key=lambda a: -a.stats.get(k, 0))[:2]]))
            found = False
            for sk in want + [None]:
                if sk is None and m.sets and (found or limited):
                    continue             # a set chosen by hand is kept whenever you own enough pieces
                sc.extra_cr = FOUR_CR.get(sk, 0)
                best = None
                if sk:
                    on = {s: top([a for a in v if a.set == sk], 5) for s, v in ranked.items()}
                    off = {s: top([a for a in v if a.set != sk], 5) for s, v in ranked.items()}
                    for o in SLOTS:
                        if all(on[s] for s in SLOTS if s != o):
                            best = search([on[s] if s != o else off[s] + on[s][:2] for s in SLOTS], sc, best)
                else:
                    best = search([top(ranked[s], 6) for s in SLOTS], sc, best)
                if best:
                    found = True
                    ids = [a.id for a in best[1]]
                    if tuple(ids) not in seen:
                        seen.add(tuple(ids))
                        out.append((describe(r, ids), ids, best[0]))
    if limited:
        out = [x for x in out if meets(m, x[1])]
        if not out:              # the shortlists missed it: take the best build from the exact search
            sc = Scorer(m, m.er)
            ways = [ids for er, cr, ids in reach(m, used) if er >= sc.min_er - 1e-6 and cr >= sc.min_cr - 1e-6]
            out = [(describe(r, ids), ids, sc(total(r, ids))) for ids in ways]
    return out


# ---------- the player's own limits ----------

def total(r, ids):
    t = {}
    for i in ids:
        for k, v in r.artifacts[i].stats.items():
            t[k] = t.get(k, 0) + v
    return t


def sheet(m, ids):
    """Stats as the character screen shows them, except 2-piece bonuses other than Energy Recharge."""
    t = {'critRate_': .05, 'critDMG_': .5, 'enerRech_': 1.0}
    gw = m.weapon and GAME['weapons'][m.weapon['key']]
    sets = [m.roster.artifacts[i].set for i in ids]
    for k, v in [*total(m.roster, ids).items(), *m.g['asc'].items(), *([gw['sub']] if gw and gw['sub'] else []),
                 *(('enerRech_', v) for s, v in ER_SETS.items() if sets.count(s) >= 2)]:
        t[k] = t.get(k, 0) + v
    return t


def meets(m, ids):
    """Does this build follow every limit?"""
    x, r = m.limit, m.roster
    if not x:
        return True
    at = {r.artifacts[i].slot: r.artifacts[i] for i in ids}
    t = sheet(m, ids)
    return (len(at) == 5 and t['enerRech_'] >= x.get('er', 0) / 100 - 1e-6 and t['critRate_'] >= x.get('cr', 0) / 100 - 1e-6
            and all(at[s].id == i for s, i in x.get('locks', {}).items())
            and all(at[s].main in v for s, v in x.get('mains', {}).items() if s not in x.get('locks', {}))
            and (not m.sets or r_set(r, ids) in m.sets) and not any(i in m.avoid and i not in x.get('locks', {}).values() for i in ids))


def reach(m, used=()):
    """Every best trade-off of Energy Recharge and CRIT Rate that follows the other limits: [(er, cr, ids)]. Empty if there is none."""
    r, x = m.roster, m.limit
    used = set(used) | m.avoid
    mains, locks = x.get('mains', {}), x.get('locks', {})
    pool = {s: [r.artifacts[locks[s]]] if s in locks else [a for a in r.artifacts.values() if a.slot == s and a.id not in used and (s not in mains or a.main in mains[s])] for s in SLOTS}

    def front(ps):
        out, high = [], -1
        for p in sorted(ps, key=lambda p: (-p[0], -p[1])):
            if p[1] > high + 1e-9:
                out.append(p)
                high = p[1]
        return out
    base = sheet(m, [])
    if m.sets:
        ways = [(k, {s for s in SLOTS if s != o}) for k in m.sets for o in SLOTS]
    else:
        ways = [(None, set())] + [(k, set(two)) for k in ER_SETS for two in itertools.combinations(SLOTS, 2)]
    out = []
    for k, on in ways:
        st = [(base['enerRech_'] + ER_SETS.get(k, 0), base['critRate_'], [])]
        for s in SLOTS:
            ps = front([(a.stats.get('enerRech_', 0), a.stats.get('critRate_', 0), a.id) for a in pool[s] if s not in on or a.set == k])
            st = front([(e + p[0], c + p[1], ids + [p[2]]) for e, c, ids in st for p in ps])
        out += st
    return front(out)


def why_not(m, used=()):
    """Which limit cannot be met, in words."""
    from copy import copy
    x, r, name = m.limit, m.roster, m.g['name']
    pct = lambda v: f'{int(v * 1000 + 1e-6) / 10:g}%'
    er, cr = x.get('er', 0) / 100, x.get('cr', 0) / 100
    fits = lambda n, u: any(e >= n.limit.get('er', 0) / 100 - 1e-6 and c >= n.limit.get('cr', 0) / 100 - 1e-6 for e, c, _ in reach(n, u))

    def without(*keys):
        n = copy(m)
        n.limit = {k: v for k, v in x.items() if k not in keys}
        if 'sets' in keys:
            n.sets = []
        return n
    start = f'{name}\'s build limits cannot be met'
    if used and fits(m, ()):
        return start + ' with the artifacts that are left once the others in this plan have theirs. Loosen a limit, or lock the pieces you want for ' + name + '.'
    ways = reach(m)
    if not ways:
        sets = ' or '.join(GAME['sets'][k]['name'] for k in m.sets)
        for s in SLOTS:
            if s in x.get('mains', {}) and s not in x.get('locks', {}) and not any(a.slot == s and a.main in x['mains'][s] and a.id not in m.avoid for a in r.artifacts.values()):
                return f'{start}: you have no free {s} with the main stat you chose.'
        if not reach(without('mains', 'locks')):
            return f'{start}: you do not have four free pieces of {sets} in different slots.'
        return f'{start}: no four pieces of {sets} fit the main stats and locked pieces you chose.'
    also = ' with your other choices for this character' if m.sets or x.get('mains') or x.get('locks') else ''
    most = max(w[0] for w in ways)
    if er > most + 1e-6:
        return f'{start}: you asked for {pct(er)} Energy Recharge, but the most your artifacts reach{also} is {pct(most)}.'
    most = max(w[1] for w in ways)
    if cr > most + 1e-6:
        return f'{start}: you asked for {pct(cr)} CRIT Rate, but the most your artifacts reach{also} is {pct(most)}.'
    most = max((w[1] for w in ways if w[0] >= er - 1e-6), default=0)
    return f'{start}: {pct(er)} Energy Recharge and {pct(cr)} CRIT Rate do not fit together{also}. With that much Energy Recharge, the most CRIT Rate is {pct(most)}.'


def search(slots, sc, best):
    """Best combination of five pieces, one from each slot's shortlist."""
    if any(not s for s in slots):
        return best
    V = [[(a, a.set, sc.vec(a.stats)) for a in s] for s in slots]
    two = {}
    for s in V:
        for _, k, _ in s:
            if k not in two:
                two[k] = sc.vec(TWO_PC.get(k, {}))
    score, pre = sc.score, []
    if sc.tight:
        rest = [sc.start[i] + max(d[2][i] for d in V[3]) + max(e[2][i] for e in V[4]) + (.2 if i == 4 else 0) + 1e-6 for i in (4, 2)]
    for a in V[0]:
        for b in V[1]:
            for c in V[2]:
                v = tuple(x + y + z for x, y, z in zip(a[2], b[2], c[2]))
                if sc.tight and (v[4] + rest[0] < sc.min_er or v[2] + rest[1] < sc.min_cr):
                    continue         # out of reach whatever the last two pieces are
                pre.append((score((v[0], v[1], v[2] + .15, v[3] + .4, v[4], v[5])), (a[0], b[0], c[0]), (a[1], b[1], c[1]), v))
    pre.sort(key=lambda x: -x[0])
    short = pre[:25]
    if sc.tight:
        sc.hard = True
        short = pre[:40] + sorted(pre[40:], key=lambda x: -score(x[3]))[:20]
    for _, tr, sets, v in short:
        for d, ds, dv in V[3]:
            v4 = tuple(x + y for x, y in zip(v, dv))
            for e, es, ev in V[4]:
                v5 = tuple(x + y for x, y in zip(v4, ev))
                al = (*sets, ds, es)
                for k in set(al):
                    if al.count(k) >= 2:
                        v5 = tuple(x + y for x, y in zip(v5, two[k]))
                val = score(v5)
                if best is None or val > best[0]:
                    best = (val, (*tr, d, e))
    sc.hard = False
    return best


def r_set(r, ids):
    cnt = {}
    for i in ids:
        cnt[r.artifacts[i].set] = cnt.get(r.artifacts[i].set, 0) + 1
    return next((k for k, n in cnt.items() if n >= 4), None)


def describe(r, ids):
    cnt = {}
    for i in ids:
        cnt[r.artifacts[i].set] = cnt.get(r.artifacts[i].set, 0) + 1
    big = [(n, k) for k, n in cnt.items() if n >= 2]
    if not big:
        return 'No set bonus'
    return ' + '.join(f"{'4-piece' if n >= 4 else '2-piece'} {GAME['sets'][k]['name']}" for n, k in sorted(big, reverse=True))
