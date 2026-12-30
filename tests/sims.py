"""Plays every built-in rotation once in the real simulator (Windows only)."""
import os, platform, sys

if platform.system() != 'Windows':
    print('Skipped: the bundled simulator is a Windows program.')
    sys.exit(0)

from gto import build, profiles
from gto.engine import Engine
from gto.roster import GAME, Roster

keys = [k for k, c in GAME['chars'].items() if c['sim'] and k in build.PROFILES]
arm = {}
for k, w in sorted(GAME['weapons'].items()):
    if w['sim'] and w['rarity'] == 4:
        arm.setdefault(w['type'], k)
roster = Roster(dict(format='GOOD', version=2, artifacts=[],
                     characters=[dict(key=k, level=90, ascension=6, constellation=0, talent=dict(auto=9, skill=9, burst=9)) for k in keys],
                     weapons=[dict(key=arm[GAME['chars'][k]['weapon']], level=90, ascension=6, refinement=1, location=k) for k in keys]))
st, jobs = build.Settings(duration=60, start=0), []
for k in keys:
    for where, ways in profiles.playstyles(k, build.PROFILES[k]).items():
        for name, rot in ways:
            for ally in ('Bennett', 'Xingqiu') if k not in ('Bennett', 'Xingqiu') else ('Sucrose',):
                me = build.Member(roster, k, carry=where == 'field', rotation=rot)
                jobs.append((k, name, build.config([build.Member(roster, ally, carry=where == 'off'), me], st, 5)))
e = Engine(max(1, (os.cpu_count() or 2) // 2))
try:
    res = e.run([j[2] for j in jobs])
finally:
    e.proc and e.proc.kill()
bad = {f"{k}, \"{n}\": {r.get('err') or 'no damage'}"[:300]: 0 for (k, n, _), r in zip(jobs, res) if r.get('err') or not r['dps'] > 0}
print('\n'.join(bad) or f'{len({j[:2] for j in jobs})} rotations of {len(keys)} characters ran without errors.')
sys.exit(bool(bad))
