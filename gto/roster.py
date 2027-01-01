"""Reads a Genshin Optimizer / GOOD export."""
import copy, json, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = json.load(open(os.path.join(HERE, 'data', 'game.json'), encoding='utf-8'))
SLOTS = ('flower', 'plume', 'sands', 'goblet', 'circlet')
PCT = {'hp_', 'atk_', 'def_', 'enerRech_', 'critRate_', 'critDMG_', 'heal_', 'physical_dmg_', 'anemo_dmg_', 'geo_dmg_',
       'electro_dmg_', 'hydro_dmg_', 'pyro_dmg_', 'cryo_dmg_', 'dendro_dmg_'}
SIM = {'hp': 'hp', 'atk': 'atk', 'def': 'def', 'hp_': 'hp%', 'atk_': 'atk%', 'def_': 'def%', 'eleMas': 'em',
       'enerRech_': 'er', 'critRate_': 'cr', 'critDMG_': 'cd', 'heal_': 'heal', 'physical_dmg_': 'phys%',
       'anemo_dmg_': 'anemo%', 'geo_dmg_': 'geo%', 'electro_dmg_': 'electro%', 'hydro_dmg_': 'hydro%',
       'pyro_dmg_': 'pyro%', 'cryo_dmg_': 'cryo%', 'dendro_dmg_': 'dendro%'}
MAIN = {'hp': 4780, 'atk': 311, 'hp_': .466, 'atk_': .466, 'def_': .583, 'eleMas': 186.5, 'enerRech_': .518, 'critRate_': .311,
        'critDMG_': .622, 'heal_': .359, 'physical_dmg_': .583}
CAPS = [20, 40, 50, 60, 70, 80, 90]
ROLL = {'hp': 254, 'atk': 16.5, 'def': 19.7, 'hp_': .0496, 'atk_': .0496, 'def_': .062, 'eleMas': 19.8, 'enerRech_': .055, 'critRate_': .033, 'critDMG_': .066}      # an average substat roll


def main_value(key, rarity, level):
    full = MAIN.get(key, .466)
    if rarity >= 5:
        base, top = .15, 20                       # a level 0 piece has about 15% of its level 20 main stat
    else:
        full, base, top = full * .7475, .18, 16
    return full * (base + (1 - base) * min(level, top) / top)


class Artifact:
    __slots__ = ('id', 'set', 'slot', 'main', 'level', 'rarity', 'location', 'subs', 'stats', 'next', 'lock')

    def __init__(self, i, a):
        self.id, self.set, self.slot, self.main = i, a['setKey'], a['slotKey'], a['mainStatKey']
        self.level, self.rarity, self.location = a.get('level', 0), a.get('rarity', 5), a.get('location', '')
        self.subs = [(s['key'], s['value']) for s in a.get('substats', []) if s.get('key')]
        more = [(s['key'], s['value']) for s in a.get('unactivatedSubstats') or [] if s.get('key') in ROLL]
        self.next, self.lock = more[0] if more else None, bool(a.get('lock'))       # the substat that appears at level 4, if the export tells
        self.stats = {self.main: main_value(self.main, self.rarity, self.level)}
        for k, v in self.subs:
            self.stats[k] = self.stats.get(k, 0) + (v / 100 if k in PCT else v)
        if self.next:
            self.next = self.next[0], self.next[1] / 100 if self.next[0] in PCT else self.next[1]

    def levelled(self):
        """The same piece at its highest level, with average luck: one roll for every four levels, spread evenly over its substats."""
        top, new = 20 if self.rarity >= 5 else 16, copy.copy(self)
        rolls = top // 4 - self.level // 4
        new.level, new.stats = top, dict(self.stats)
        new.stats[self.main] += main_value(self.main, self.rarity, top) - main_value(self.main, self.rarity, self.level)
        subs = [k for k, _ in self.subs]
        if len(subs) < 4:
            rolls -= 1           # the first roll adds a new substat, which not every export tells
            if self.next:
                subs.append(self.next[0])
                new.stats[subs[-1]] = new.stats.get(subs[-1], 0) + self.next[1]
        for k in subs:
            new.stats[k] = new.stats.get(k, 0) + ROLL.get(k, 0) * (1 if self.rarity >= 5 else .8) * rolls / len(subs)
        return new

    def show(self):
        return dict(id=self.id, set=self.set, setName=GAME['sets'].get(self.set, {}).get('name', self.set), slot=self.slot,
                    main=self.main, level=self.level, rarity=self.rarity, subs=self.subs, location=self.location)


class Roster:
    def __init__(self, good, min_level=None):
        if not isinstance(good, dict) or 'characters' not in good or 'artifacts' not in good:
            raise ValueError('This is not a Genshin Optimizer export. In Genshin Optimizer open Settings, then Database, then Download.')
        self.weapons = [dict(w, id=i) for i, w in enumerate(good.get('weapons', [])) if w.get('key') in GAME['weapons']]
        at = {w['location']: w for w in self.weapons if w.get('location')}
        self.chars, self.unknown = {}, []
        for c in good['characters']:
            k = c['key']
            g = GAME['chars'].get(k)
            if not g:
                self.unknown.append(k)
                continue
            cap = CAPS[max(0, min(6, c.get('ascension', 0)))]
            level = min(c.get('level', 1), 90)
            weapon = at.get(k) or (at.get('Traveler') if k.startswith('Traveler') else None)
            self.chars[k] = dict(key=k, level=level, cap=max(cap, level), cons=c.get('constellation', 0), talent=c.get('talent', {}),
                                 weapon=weapon and weapon['id'])
        good_ones = [(i, a) for i, a in enumerate(good['artifacts']) if a.get('rarity', 0) >= 4 and a.get('setKey') in GAME['sets']]
        # Level 16 and up, unless that leaves too few pieces for three teams: 12 for every slot.
        enough = lambda lv: all(sum(a['slotKey'] == s and a.get('level', 0) >= lv for _, a in good_ones) >= 12 for s in SLOTS)
        self.artifact_level = min_level if min_level is not None else next((lv for lv in (16, 12, 8, 4) if enough(lv)), 0)
        self.artifacts = {i: Artifact(i, a) for i, a in good_ones if a.get('level', 0) >= self.artifact_level}
        self.every = {i: Artifact(i, a) for i, a in good_ones if a['rarity'] >= 5}       # all 5-star pieces, whatever their level
        self.total_artifacts = len(good['artifacts'])

    def equipped(self, char):
        loc = 'Traveler' if char.startswith('Traveler') else char
        return [a.id for a in self.artifacts.values() if a.location in (loc, char)]

    def weapon_by_id(self, i):
        return next((w for w in self.weapons if w['id'] == i), None)

    def usable_weapons(self, char, min_level=70):
        t = GAME['chars'][char]['weapon']
        ws = [w for w in self.weapons if GAME['weapons'][w['key']]['type'] == t and GAME['weapons'][w['key']]['sim'] and w.get('level', 1) >= min_level]
        return sorted(ws, key=lambda w: (-GAME['weapons'][w['key']]['rarity'], -w['level']))
