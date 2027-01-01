"""Energy and rotation: how much Energy Recharge everyone needs in one team, and what a real run of the rotation looks like."""
import copy
from . import build
from .artifacts import dressed
from .build import BASE_KEY, config, sheet
from .optimizer import UserError
from .roster import GAME, ROLL

STEPS = [round(1 + .1 * i, 2) for i in range(21)]     # 100% to 300%
WORTH = .02       # smaller gains are not worth a change
MOST = 8          # substat rolls to trade away at most


def bump(m, **stats):
    """The same character with more (or less) of some stats."""
    a, *rest = [m.roster.artifacts[i] for i in m.artifacts]
    a = copy.copy(a)
    a.stats = {**a.stats, **{k: a.stats.get(k, 0) + v for k, v in stats.items()}}
    return dressed(m, [a, *rest])


def at(m, er):
    return bump(m, enerRech_=er - sheet(m, m.artifacts)['enerRech_'])


def bursts(m):
    """Does this character use their burst in this rotation?"""
    s = m.script
    return 'burst' in s or any('Q' in part for i, part in enumerate(s.split('`')) if i % 2 == 0)


def judge(curve, now, had, roll):
    """Should this character have more Energy Recharge, or less? curve: [(er, damage, bursts)] with damage 1 and `had` bursts as
    it is now, roll: what one roll of their best other substat adds. Returns (er, floor): the better amount or None, and the
    lowest amount that keeps the damage."""
    per = lambda e: (e - now) / ROLL['enerRech_']
    below = max((d for e, d, _ in curve if e < now), default=0)
    # without extra bursts, or if less would do as well, or with a good neighbour missing, more damage is only the fixed rotation falling into place
    more = [(min(d, nd) - 1 - roll * per(e), e) for (e, d, b), (_, nd, _) in zip(curve, curve[1:] + curve[-1:]) if e > now + .02 and b >= had + .3 and d > below + .01]
    low, down, up = now, [], max(more, default=(0, None))
    for e, d, b in reversed([c for c in curve if c[0] < now]):
        if d < .985:
            break
        low = e
        if b >= had - .3 and -MOST <= per(e) < -1:
            down.append((min(d, 1) - 1 - roll * per(e), e))
    spare = max(down, default=(0, None))
    gain, er = max(up, spare, key=lambda x: x[0])
    return (er if gain >= WORTH else None), low


def source(k, ms):
    """The simulator's name for where energy came from, in words."""
    fixed = {'drop': 'Enemies', 'na-ca-on-hit': 'Own normal attacks', 'electro-res': 'Electro resonance'}
    if k in fixed:
        return fixed[k]
    who = next((m for m in ms if k == m.g['sim'] or k.startswith(m.g['sim'] + '-')), None)
    if who:
        return who.g['name']
    if k.startswith('favonius'):
        who = next((m for m in ms if k.endswith('-' + m.g['sim'])), None)
        return 'Favonius weapon' + (f" ({who.g['name']})" if who else '')
    for kind in ('weapons', 'sets'):
        x = next((v['name'] for v in GAME[kind].values() if v['sim'] and v['sim'] == k.replace('-', '')), None)
        if x:
            return x
    return k.replace('-', ' ').capitalize()


async def raw(o, cfgs, text, lo, hi):
    """Simulations that report every action and all energy, instead of averages."""
    out = o.e.run(['# detail\n' + c for c in cfgs], lambda d, n: o.say(text, lo + (hi - lo) * d / max(1, n)), o.stop)
    if hasattr(out, '__await__'):
        out = await out
    return out


async def helper(o, spec):
    spec, rebuilt = o.as_worn(spec)
    res = await o.optimise(spec, hi=.4)
    ms = o.members(res['spec'])
    who = [m for m in ms if bursts(m) and len(m.artifacts) == 5]
    swap = lambda m, n: [n if x is m else x for x in ms]
    sheets = {m.key: sheet(m, m.artifacts) for m in ms}
    todo = []
    for m in who:
        now = sheets[m.key]['enerRech_']
        todo += [(m, 'er', e, at(m, e)) for e in STEPS if e <= max(2.5, now + .3)]
        for k in dict.fromkeys(['critDMG_', 'critRate_', 'eleMas'] + [BASE_KEY.get(x, 'eleMas') for x in m.p['scale']]):
            if k != 'critRate_' or sheets[m.key]['critRate_'] < .85:       # what other substats are worth, measured over four rolls
                todo.append((m, k, None, bump(m, **{k: 4 * ROLL[k]})))
    rs = await o.sims([config(ms, o.st, 2000)] + [config(swap(m, n), o.st, 300) for m, _, _, n in todo], 'Trying more and less Energy Recharge', .4, .8)
    steps = [(m, e, n) for m, k, e, n in todo if k == 'er']
    look = await raw(o, [config(ms, o.st, 30)] + [config(swap(m, n), o.st, 30) for m, _, n in steps], 'Counting bursts', .8, .92)
    if look[0].get('err') or not look[0].get('detail'):
        raise UserError('The simulator could not show this rotation.')
    base, out = rs[0]['dps'], []
    counts = {(m.key, e): x for (m, e, _), x in zip(steps, look[1:])}
    mine = lambda x, m: next(d for c, d in zip(x['chars'], x['detail']['chars']) if c['name'] == m.g['sim'])
    trades = []
    for m in ms:
        y, now = mine(look[0], m), sheets[m.key]['enerRech_']
        came = {}
        for k, v in y['from'].items():
            n = source(k, ms)
            came[n] = came.get(n, 0) + v
        row = dict(key=m.key, name=m.g['name'], ele=m.g['ele'], carry=m.carry, now=now, bursts=y['bursts'], first=y['first'], cost=y['cost'], uses=m in who, verdict='none',
                   sources=sorted(({'name': k, 'amount': v} for k, v in came.items() if v >= 1), key=lambda x: -x['amount']))
        out.append(row)
        if m not in who:
            continue
        curve, rolls = [], []
        for (n, k, e, _), x in zip(todo, rs[1:]):
            if n is m and not x.get('err'):
                if k == 'er':
                    z = counts[m.key, e]
                    curve.append((e, x['dps'] / base, mine(z, m)['bursts'] if z.get('detail') else 0))
                else:
                    rolls.append(((x['dps'] / base - 1) / 4, k))
        roll, best = max(rolls, default=(0, 'critDMG_'))
        roll = max(0, roll)
        er, low = judge(curve, now, y['bursts'], roll)
        row.update(verdict='fine', low=low, roll=roll, best=best, curve=[dict(er=e, dps=d, bursts=b) for e, d, b in curve])
        if er:
            n = (now - er) / ROLL['enerRech_']
            # less Energy Recharge is tried together with the substats it makes room for
            trades.append((row, er, n, at(m, er) if n < 0 else bump(m, enerRech_=er - now, **{best: n * ROLL[best]}), m))
    if trades:          # every piece of advice is simulated again, with many more fights
        cs = await o.sims([config(swap(m, n), o.st, 2000) for _, _, _, n, m in trades], 'Checking the advice', .92, 1)
        for (row, er, n, _, m), x in zip(trades, cs):
            gain = 0 if x.get('err') else x['dps'] / base - max(1, next(c['dps'] for c in row['curve'] if c['er'] == er) if n > 0 else 1) + min(0, n) * row['roll']
            if gain >= WORTH:
                row.update(verdict='more' if n < 0 else 'less', want=er, gain=gain, rolls=abs(n), wantBursts=next(c['bursts'] for c in row['curve'] if c['er'] == er))
    order = [next(m.key for m in ms if m.g['sim'] == c['name']) for c in look[0]['chars']]
    return dict(teams=[res], energy=out, rebuilt=rebuilt, full=o.st.start is None, length=look[0]['detail']['dur'], order=order, acts=[[a['t'], a['c'], a['a']] for a in look[0]['detail']['acts']])
