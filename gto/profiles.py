"""What the tool knows about playing each character. Edit data/my_profiles.json to override any of it.

Rotation shorthand
  E = tap skill      Eh = hold skill      Q = burst (only if ready)     Q! = burst, wait for it
  N3 = 3 normals     C = charged attack   A = aimed shot   D = dash   J = jump   P = high plunge
  W30 = wait 30 frames
  |  splits a rotation into parts. A part that starts with E or Q is skipped while that is on cooldown.
     Start a part with ! to always play it.
  >> splits an on-field rotation: what is before it is played before the supports, the rest after them.
  ~ lists alternatives. The tool tries each one in your team and keeps the best.
Anything between backticks is passed to gcsim as it is.
"""
S = dict(
 glad='GladiatorsFinale', wt='WanderersTroupe', no='NoblesseOblige', vv='ViridescentVenerer', cw='CrimsonWitchOfFlames',
 tf='ThunderingFury', bs='BlizzardStrayer', hod='HeartOfDepth', totm='TenacityOfTheMillelith', pf='PaleFlame',
 sr='ShimenawasReminiscence', eosf='EmblemOfSeveredFate', husk='HuskOfOpulentDreams', ohc='OceanHuedClam',
 vh='VermillionHereafter', echo='EchoesOfAnOffering', dm='DeepwoodMemories', gd='GildedDreams', dpc='DesertPavilionChronicle',
 fopl='FlowerOfParadiseLost', nd='NymphsDream', mh='MarechausseeHunter', gt='GoldenTroupe', sodp='SongOfDaysPast',
 nwew='NighttimeWhispersInTheEchoingWoods', fohw='FragmentOfHarmonicWhimsy', ur='UnfinishedReverie', scroll='ScrollOfTheHeroOfCinderCity',
 oc='ObsidianCodex', dg='FinaleOfTheDeepGalleries', lno='LongNightsOath', night='NightOfTheSkysUnveiling', silk='SilkenMoonsSerenade',
 aub='AubadeOfMorningstarAndMoon', wind='ADayCarvedFromRisingWinds', dis='DisenchantmentInDeepShadow', furn='HeartOfTheFurnace',
 gift='CelestialGift', scar='ScarletProof', epo='EpochalAdvent', ap='ArchaicPetra', inst='Instructor', exile='TheExile',
 blood='BloodstainedChivalry', ech='EchoesOfAnOffering', lava='Lavawalker', bolide='RetracingBolide')

# name: (scaling, damage kind, ER target %, sets, support rotation, carry rotation)
# damage kind: el = elemental DMG% counts, ph = physical, rx = reaction DMG (DMG% goblets do nothing), - = damage does not matter
R = '''
Albedo|def|el|100|gt husk scroll|E|
Alhaitham|em atk|el|125|gd dm ur||E | Q | ! N3 C N3 C
Aloy|atk|el|120|bs no|E | Q|E | Q | ! N4 N4
Alyosha|atk|el|170|no furn dis eosf totm|E | Q|
Amber|atk|el|200|no eosf|Q|
Anastasya|atk|rx|120|epo dis bs furn mh|E | Q|`if .{k}.skill.ready { {k} skill[hold=1]; } if .{k}.burst.ready { {k} burst; while .{k}.status.anastasya-evernight { {k} attack; } if .{k}.status.anastasya-unseal { {k} skill; } {k} attack:15; } else { {k} attack:10; }` ~ `if .{k}.skill.ready { {k} skill[hold=1]; } if .{k}.burst.ready { {k} burst; while .{k}.status.anastasya-evernight { {k} attack; } if .{k}.status.anastasya-unseal { {k} skill; } {k} attack:20; } else { {k} attack:10; }` ~ `if .{k}.skill.ready { {k} skill[hold=1]; } if .{k}.burst.ready { {k} burst; while .{k}.status.anastasya-evernight { {k} attack:3; {k} dash; } if .{k}.status.anastasya-unseal { {k} skill; } {k} attack:3; {k} dash; {k} attack:3; {k} dash; {k} attack:3; {k} dash; {k} attack:3; {k} dash; {k} attack:3; {k} dash; } else { {k} attack:3; {k} dash; {k} attack:3; {k} dash; {k} attack:3; {k} dash; }` ~ `if .{k}.skill.ready { {k} skill[hold=1]; } for let i=0; i<10; i=i+1 { if .{k}.burst.ready { i = 99; } else { {k} attack; } } if .{k}.burst.ready { {k} burst; while .{k}.status.anastasya-evernight { {k} attack; } if .{k}.status.anastasya-unseal { {k} skill; } {k} attack:15; } else { {k} attack:1; }` ~ `if .{k}.skill.ready { {k} skill[hold=1]; } for let i=0; i<20; i=i+1 { if .{k}.burst.ready { i = 99; } else { {k} attack; } } if .{k}.burst.ready { {k} burst; while .{k}.status.anastasya-evernight { {k} attack; } if .{k}.status.anastasya-unseal { {k} skill; } {k} attack:15; } else { {k} attack:1; }`
Aino|em|-|180|silk scroll inst eosf|E | Q|
AratakiItto|def|el|120|husk|E|E | Q | ! N4 N4 N4 C C C C
Arlecchino|atk|el|100|fohw glad ur||E >> ! N1 C N4 N4 N4 N4 ~ E >> ! D C N3 D N3 D N3 D N3 D N3 D N3 D N3 D ~ E >> ! C N6 N6 N6 ~ E >> ! N1 C N3 N3 N3 N3 N3 N3
Baizhu|hp|-|170|dm no totm|E | Q|
Barbara|hp|-|150|ohc totm no|E|
Beidou|atk|el|180|eosf tf gt no|E | Q|
Bennett|hp|-|190|no inst|E | Q|
Candace|hp|-|200|no eosf totm|E | Q|
Charlotte|atk|el|170|no gt furn dis|Eh | Q|
Chasca|atk|el|120|oc wt||E `{k} aim[hold=1,bullets=6], aim[hold=1,bullets=6], aim[hold=1,bullets=6];` | Q | ! N3
Chevreuse|hp|-|180|no scroll inst|Eh | Q|
Chiori|def|el|110|gt husk|E W6 E | Q|
Chongyun|atk|el|140|no bs furn|E | Q|
Citlali|em|el|130|scroll no inst|E | Q|
Clorinde|atk|el|110|fohw tf glad||E N3 E N3 E N3 E N3 E | Q
Collei|atk|el|180|dm inst no|E | Q|
Columbina|hp|rx|120|aub silk hod|E | Q|E | Q | ! N3 C C
Cyno|em atk|el|120|gd tf||Q | E | ! N5 N5 E N5 N5 E N5 N5
Dahlia|hp|-|180|no totm|E | Q|
Danica|atk|rx|160|totm no dis furn eosf|E | Q|E | Q | ! N4 N4 N4
Dehya|hp atk|el|140|totm eosf vh|E|E | Q | ! N3
Diluc|atk em|el|110|cw mh||E N1 E N1 E | Q | ! N3 N3 N3
Diona|hp|-|170|totm no inst|Eh | Q|
Dori|hp|-|200|no inst|E | Q|
Durin|atk|el|140|no cw eosf|E | Q|
Emilie|atk|el|120|ur dm gt|E | Q|
Escoffier|atk|el|140|gt no furn bs|E | Q|
Eula|atk|ph|130|pf blood||E | Q | ! N4 | Eh | ! N4 N4
Faruzan|atk|-|220|vv no totm|E | Q | ! `{k} aim[hold=1];`|
Fischl|atk|el|120|gt tf dis furn|E | Q|
Flins|atk|rx|112|night silk tf glad||! E N1 E Q N4 D N2 E N1 Q N4 D N2 E N1 Q N2
Freminet|atk|ph|100|pf blood no|E|E E | Q | ! N4
Furina|hp|el|150|gt totm no|E | Q|
Gaming|atk em|el|120|cw mh glad||E `{k} low_plunge;` | Q | ! N2
Ganyu|atk em|el|100|wt bs no|Q|Q | E | ! A A A A
Gorou|def|-|200|husk no|E | Q|
HuTao|hp em|el|100|cw sr mh||E N1 C D N1 C D N1 C D N1 C D N1 C D N1 C D N1 C | Q
Iansan|atk|-|180|scroll no|E | Q|
Ifa|em|el|140|vv scroll inst|E | Q|E N3 | Q | ! N3
Illuga|def em|-|160|silk scroll inst husk|E | Q|
Ineffa|atk|rx|120|silk aub no tf|E | Q|
Jahoda|atk|-|180|vv silk scroll no|E | Q|
Jean|atk em|-|180|vv no|E | Q|
KaedeharaKazuha|em|el|160|vv|E P | Q|E P | Q | ! N3
Kaeya|atk|el|180|no eosf bs furn dis|E | Q|
KamisatoAyaka|atk|el|140|bs furn dis||E D N2 C | Q | ! N3 C N3 C
KamisatoAyato|atk hp|el|110|hod glad gd|Q|Q | E N5 N5 N5
Kaveh|em|rx|140|fopl gd||E | Q | ! N4 N4
Keqing|atk em|el|110|tf gd dis furn||E E | Q | ! N1 C N1 C N1 C N1 C
Kinich|atk|el|110|oc ur glad||E `while .{k}.nightsoul.state { if .{k}.nightsoul.points >= 20 { {k} skill[hold=1]; } else { {k} attack; } }` | Q
Kirara|hp|-|140|totm no dm|E | Q|
Klee|atk|el|110|cw wt||E | Q | ! N1 C N1 C N1 C
KujouSara|atk|-|200|no eosf|E W60 | Q|
KukiShinobu|em|rx|110|fopl gd totm|E|
LanYan|atk|-|150|scroll vv totm|E | Q|
Lauma|em|rx|150|silk dm gd|E | Q|
Layla|hp|-|140|totm no|E | Q|
Linnea|def|rx|130|aub silk husk gt|E | Q|
Lisa|atk em|el|180|no tf|E | Q|
Lynette|atk|-|180|vv no|E | Q|
Lyney|atk|el|110|mh||! A A | E | Q
Mavuika|atk em|el|100|oc scroll|E|E >> Q `while .{k}.status.mavuika-burst { {k} attack:5; if .{k}.status.mavuika-burst { {k} dash; } }`
Mika|hp|-|180|no totm|E | Q|
Mona|atk em|-|180|no eosf|E | Q|
Mualani|hp|el|100|oc||E `let b = 0; while .{k}.nightsoul.state && b < 3 { if .{k}.momentum < 3 { {k} walk[f=1]; } else { {k} attack; b = b + 1; } }` `{k} skill;` | Q ~ Q | E `let b = 0; while .{k}.nightsoul.state && b < 3 { if .{k}.momentum < 3 { {k} walk[f=1]; } else { {k} attack; b = b + 1; } }` | Q
Nahida|em|el|110|dm gt gd|E | Q|E | Q | ! N4 N4
Navia|atk|el|120|nwew gt glad||E N3 | Q | ! N3
Neuvillette|hp|el|110|mh hod||E C | Q C C | ! C
Nicole|atk|-|160|no scroll|E | Q|
Nilou|hp em|-|110|fopl gd totm|E N2|
Ningguang|atk|el|130|no glad ap|E | Q|E | Q | ! N1 C N1 C
Noelle|def atk|el|140|husk mh||E | Q | ! N4 N4 N4
Odette|atk|rx|130|furn dis bs no|E E | Q|
Ororon|atk|el|130|scroll no tf|E | Q|
Prune|atk em|-|170|vv no|E | Q|
Qiqi|atk|rx|130|furn dis no totm ohc|E | Q|
RaidenShogun|atk|el|200|eosf no|E|E | Q N3 C N3 C N3 C
Razor|atk|ph|120|pf blood tf||E | Q | ! N4 N4
Rosaria|atk|el|140|no bs furn dis|E | Q|
Sandrone|atk|rx|110|dis furn glad||! E `{k} charge[beams=3];` E Q `{k} charge[beams=3];` E ~ ! `{k} charge[beams=3];` E Q `{k} charge[beams=3];` E `{k} charge[beams=3];` E ~ ! E `{k} charge[beams=3];` E Q `{k} charge[beams=3];` E `{k} charge[beams=3];` E ~ ! C E C E C E | Q
SangonomiyaKokomi|hp|-|140|ohc totm no|E | Q|E | Q | ! N3
Sayu|em atk|-|180|vv no|E | Q|
Sethos|em|el|130|wt gd||E | Q | ! N3 N3 N3
Shenhe|atk|-|170|no totm glad|E | Q|
ShikanoinHeizou|atk em|el|120|vv||E | Q | ! N5
Sigewinne|hp|-|140|sodp ohc totm|E | Q|
Skirk|atk|el|100|dg mh glad||E N3 Q N3 C N3 C N3 C
Sucrose|em|-|130|vv silk|E | Q|E | Q | ! N4
Tartaglia|atk|el|110|hod nd||E N3 C N3 C N3 C N3 C Q E | ! A
Thoma|hp|-|200|no totm eosf|E | Q|
Tighnari|em atk|el|110|wt gd ur dm|E | Q|E | ! A A A A | Q
TravelerAnemo|em|-|180|vv|E | Q|
TravelerCryo|atk|el|160|no furn dis totm|E | Q|
TravelerDendro|atk em|-|180|dm inst|E | Q|
TravelerElectro|atk|el|180|no eosf dis|E | Q|
TravelerGeo|atk|el|160|no ap|E | Q|
TravelerHydro|atk hp|el|180|no hod|E | Q|
TravelerPyro|atk|el|160|scroll no|E | Q|
Varesa|atk|el|110|lno oc glad||! `for let v = 0; v < 6; v = v + 1 { if .{k}.skill.ready { {k} skill, attack, high_plunge[collision=1]; } else { {k} charge, high_plunge[collision=1]; } if .{k}.energy >= 30 && .{k}.status.apex-drive { {k} burst; } }` ~ ! `for let v = 0; v < 4; v = v + 1 { if .{k}.skill.ready { {k} skill, attack, high_plunge[collision=1]; } else { {k} charge, high_plunge[collision=1]; } if .{k}.energy >= 30 && .{k}.status.apex-drive { {k} burst; } }`
Varka|atk|el|120|wind vv glad||E `{k} attack:2; if .{k}.cons == 0 { {k} charge; } else { {k} skill; } {k} attack:2, charge; {k} attack:2;  if .{k}.skill.ready { {k} skill; }  {k} attack:2, charge; {k} attack:2;  if .{k}.skill.ready { {k} skill; }  {k} attack, charge;` ~ E `{k} attack:2; if .{k}.cons == 0 { {k} charge; } else { {k} skill; } {k} attack:2, charge; {k} attack:2;  if .{k}.skill.ready { {k} skill; }  {k} attack:2, charge; {k} attack:2;  if .{k}.skill.ready { {k} skill; }  {k} attack, charge;` | Q
Venti|em|el|160|vv wind|E | Q|E | Q | ! N5 N5
Vodyanitsa|hp|-|160|no totm silk|E | Q|
Wanderer|atk|el|110|dpc vv wind||E N3 N3 N3 N3 N3 N3 | Q
Wriothesley|atk|el|110|mh bs furn dis||E N5 C N5 C | Q ~ E N5 N5 N5 | Q
Xiangling|atk em|el|180|eosf cw no|E | Q|
Xianyun|atk|-|180|vv no|E P | Q|
Xiao|atk|el|130|vh mh dpc||E E Q `for let i=0; i<10; i=i+1 { if .{k}.status.xiaoburst { {k} jump, high_plunge; } }`
Xilonen|def|-|120|scroll|E N2 | Q|
Xingqiu|atk|el|180|eosf no hod|E | Q|
Xinyan|atk|ph|180|no pf|E | Q|
YaeMiko|atk em|rx|110|dis gt tf furn|E E E | Q|E E E | Q | ! N3 N3
Yanfei|atk em|el|120|cw wt||E | Q | ! N3 C N3 C
Yaoyao|hp|-|140|dm totm|E | Q|
Yelan|hp|el|160|eosf no hod|E E | Q|
Yoimiya|atk em|el|110|sr ech cw||E N5 N5 N5 | Q
YumemizukiMizuki|em|el|130|vv dis|E | Q|E `while .{k}.status.dreamdrifter-state > 190 { if .{k}.burst.ready { {k} burst; } else { wait(1); } }` | ! N1 ~ E W240 | Q | ! N3
YunJin|def|-|180|no husk|E | Q|
Zhongli|hp|-|110|totm no ap|Eh | Q|
Zibai|def|rx|120|night husk silk aub||E `if .{k}.cons >= 1 { {k} skill; } for let z = 0; z < 4; z = z + 1 { if .{k}.burst.ready { {k} burst, attack, skill; } else { {k} attack:4, skill; } if !.{k}.status.zibai-skill { z = 9; } }`
'''
SUSTAIN = set('Alyosha Baizhu Barbara Bennett Charlotte Chevreuse Citlali Dahlia Danica Diona Dori Escoffier Ineffa Jahoda Jean Kirara KukiShinobu LanYan Layla Linnea Mika Noelle Qiqi SangonomiyaKokomi Sayu Sigewinne Thoma TravelerHydro Vodyanitsa Xianyun Xilonen Yaoyao Zhongli'.split())


# Names for playstyles that are scripts rather than shorthand
STYLE_NAMES = {
    'Anastasya': ['Hold skill, burst, normals until the seal breaks, Doom, 15 normals', 'Hold skill, burst, normals until the seal breaks, Doom, 20 normals',
                  'Hold skill, burst, 3 normals and a dash until the seal breaks, Doom, then 3 normals and a dash 5 times',
                  'Hold skill, up to 10 normals until the burst is ready, burst, normals until the seal breaks, Doom, 15 normals',
                  'Hold skill, up to 20 normals until the burst is ready, burst, normals until the seal breaks, Doom, 15 normals'],
    'Mualani': ['Skill, 3 bites at full momentum, leave the skill, burst', 'Burst, skill, 3 bites at full momentum'],
    'Varka': ['Skill, then 2 normals and a charged attack in turn, with skills between', 'Skill, then 2 normals and a charged attack in turn, with skills between, then burst'],
    'Varesa': ['Skill or charged attack, then plunge, 6 times; special burst when ready', 'Skill or charged attack, then plunge, 4 times; special burst when ready'],
    'Wriothesley': ['Skill, 5 normals and a charged attack twice, burst', 'Skill, 5 normals 3 times, burst'],
    'YumemizukiMizuki': ['Skill, float with the burst inside, 1 normal', 'Skill, float 4 seconds, burst, 3 normals'],
    'Chasca': ['Skill, 3 full six-bullet shots, burst, 3 normals'],
    'Gaming': ['Skill with its plunge, burst, 2 normals'],
    'Kinich': ['Skill, then normals until the cannon is charged, fire, repeat, burst'],
    'Xiao': ['Skill twice, burst, 10 jump plunges'],
    'Zibai': ['Skill, then 4 normals and the special skill in turn, burst in between'],
    'Mavuika': ['Skill, supports, burst, then 5 normals and a sprint until it ends'],
    'Sandrone': ['Skill, beam, skill, burst, beam, skill', 'Beam, skill, burst, beam, skill, beam, skill', 'Skill, beam, skill, burst, beam, skill, beam, skill'],
}

# Harder ways to play that the tool offers but never chooses by itself
OPTIONAL = {
    'Mavuika': [('Skill, supports, burst, then hold the charged attack until it ends (harder)', 'E >> Q `while .{k}.status.mavuika-burst { {k} charge; }`'),
                ('Skill, supports, burst, then 2 charged hits and a dash, 4 times (hardest)', 'E >> Q `' + '{k} charge; {k} charge; {k} dash[charge_cancel=1,travel=12]; ' * 4 + '{k} charge;`')],
}


def playstyles(key, p):
    """Built-in ways to play a character: {'field': [(name, rotation)], 'off': [...]}"""
    names = STYLE_NAMES.get(key, [])
    field = [(names[i] if i < len(names) else r.replace('!', '').replace('>>', 'then supports, then').strip() if '`' not in r else f'Built-in {i + 1}', r)
             for i, r in enumerate([p['carry'], *p['alts']] if p['carry'] else [])] + OPTIONAL.get(key, [])
    off = [('Always skill and burst' if 'Q' in p['support'] else 'The usual way', p['support'])] if p['support'] else []
    parts = split_parts(p['support'])
    skill = [x.strip() for x in parts if x.strip().startswith('E')]
    if skill and any(x.strip().startswith('Q') for x in parts):
        off.append(('Skill only, never burst', ' | '.join(skill)))
    return dict(field=field, off=off)


def style_name(key, p, rot, carry):
    """The readable name of a built-in rotation, or empty for the player's own script."""
    return next((n for n, r in playstyles(key, p)['field' if carry else 'off'] if r == rot), '')


def load():
    out = {}
    for line in R.strip().splitlines():
        head = [x.strip() for x in line.split('|', 5)[:5]]
        sup, car = split_rot(line.split('|', 5)[5])
        alts = [x.strip() for x in car.split('~')]
        car = alts[0]
        out[head[0]] = dict(alts=alts[1:], scale=head[1].split(), kind=head[2], er=float(head[3]),
                            sets=[S[s] for s in head[4].split() if s in S], support=sup, carry=car,
                            sustain=head[0] in SUSTAIN)
    return out


def split_rot(t):
    """'support|carry': the separator is the only '|' with no space on at least one side."""
    quoted = False
    for i, ch in enumerate(t):
        if ch == '`':
            quoted = not quoted
        if ch == '|' and not quoted:
            left = i == 0 or t[i - 1] != ' '
            right = i == len(t) - 1 or t[i + 1] != ' '
            if left or right:
                return t[:i].strip(), t[i + 1:].strip()
    return t.strip(), ''


def to_gcsl(key, rot):
    """Turn the shorthand into a gcsim script for one character."""
    import re
    out = []
    for part in split_parts(rot):
        part = part.strip()
        if not part:
            continue
        force = part.startswith('!')
        toks = re.findall(r'`[^`]*`|\S+', part.lstrip('! '))
        body = []
        for i, t in enumerate(toks):
            first = i == 0 and not force
            if t.startswith('`'):
                body.append(t.strip('`').replace('{k}', key))
            elif t in ('E', 'Eh'):
                a = f'{key} skill{"[hold=1]" if t == "Eh" else ""};'
                body.append(a)
            elif t == 'Q':
                body.append(f'{key} burst;' if first else f'if .{key}.burst.ready {{ {key} burst; }}')
            elif t == 'Q!':
                body.append(f'{key} burst;')
            elif re.fullmatch(r'N\d+', t):
                body.append(f'{key} attack:{t[1:]};')
            elif re.fullmatch(r'W\d+', t):
                body.append(f'wait({t[1:]});')
            elif t in ('C', 'D', 'J', 'P', 'A'):
                body.append(f'{key} ' + {'C': 'charge', 'D': 'dash', 'J': 'jump', 'P': 'high_plunge', 'A': 'aim[hold=1]'}[t] + ';')
            else:
                raise ValueError(f'"{t}" is not a rotation step. Use E, Eh, Q, N3, C, A, D, J, P or W30.')
        code = ' '.join(body)
        if not force and toks[0] in ('E', 'Eh', 'Q'):
            code = f'if .{key}.{"burst" if toks[0] == "Q" else "skill"}.ready {{ {code} }}'
        out.append(' ' + code)
    return '\n'.join(out) + '\n' if out else ''


def split_parts(t):
    out, cur, q = [], '', False
    for ch in t:
        if ch == '`':
            q = not q
        if ch == '|' and not q:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    return out + [cur]
