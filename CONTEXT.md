# Project context

Handover notes for continuing this project in Claude Code. Last updated 29 December 2026.
This repository is public: never commit a roster export or other personal data (`data/roster*.json` and `/*.json` are ignored).

## Goal

A reusable optimizer for Genshin Impact that uses the player's **real artifacts** to:

1. compare teams they build, with all buffs, reactions and energy simulated
2. suggest teammates for an on-field character
3. split the roster into three teams for **Stygian Onslaught, Dire** with no shared characters, weapons or artifacts
4. check teams against the season's bosses

What matters is the best result **for the team**, and that all three fights are **as comfortable as possible**, not that one team has a huge number.

## Player preferences and domain rules

- High ping: avoid builds that need perfect timing. Ping is a setting.
- No Mavuika charged-attack spin combos (too hard to execute).
- Shattering Ice (Cryo resonance CRIT Rate) is off for this player because it is rarely active. New users start with it on; the choice is saved in the browser.
- Flins needs only 110 to 115% ER.
- All character quests are done, so quest passives are active. Others can switch them off in Settings (`Settings.quests`, sent to gcsim as `revelation=0`).
- Alyosha always bursts, so he is the normal Noblesse Oblige holder. Odette normally wears Heart of the Furnace and does not need her burst.
- Off-field characters may run damage or support builds. Decide by simulated team DPS.
- The same four-piece team set on two characters does not stack, so never assign it twice (Tenacity, Noblesse and so on).
- Share supports between the teams: if one team has time to spare, move a support to the tight one.
- Prefer line-ups with recorded clears when it is close. Be sceptical of unusual ones.

## Where things are

| Path | What |
|---|---|
| `app.py` | Local server (standard library only), port 8765, 127.0.0.1 only |
| `gto/roster.py` | Reads a Genshin Optimizer (GOOD) export |
| `gto/profiles.py` | Per character: scaling, damage kind, ER target, usual sets, support and carry rotations. The rotation shorthand is explained at the top |
| `gto/build.py` | Builds the simulator config, shortlists artifacts (`candidates`, `Scorer`) |
| `gto/optimizer.py` | Optimising a team, ranking, three-team planner, boss check |
| `gto/service.py` | Jobs and state shared by both versions |
| `gto/engine.py` | Windows/Linux: talks to `engine/teamengine.exe` over pipes |
| `gto/browser.py`, `web/pyworker.js`, `web/simworker.js`, `web/backend.js` | GitHub Pages version: the same Python in Pyodide, simulator as WebAssembly in web workers |
| `web/app.js`, `web/style.css` | The page for both versions |
| `data/bosses.json` | Boss HP, resistances, shield estimates. Update each season |
| `data/clears.json` | Recorded clears |
| `data/benchmarks.json` | Record DPS runs and per-line-up corrections |
| `data/game.json` | Generated character, weapon and set data |
| `engine/source/changes.patch` | All changes to gcsim commit `f5fcd806` |
| `tools/` | Development scripts, see below |

Live page: https://madham97.github.io/genshin-team-optimizer/ (GitHub Pages, branch `main`, root folder, deploys on push).

### Things that are easy to break

- A new file in `gto/` must also be added to `SRC` in `web/pyworker.js`, or the web page crashes. This has happened once.
- `gto/` must run in Pyodide and on Python 3.8+, with no packages.
- `Optimizer` methods are `async`. The local engine returns a list and the browser engine returns an awaitable, and `sims()` handles both.
- `Engine.submit` must not hold `lock` while writing to the pipe, or it deadlocks with the reader.
- Keep `.nojekyll`, otherwise Pages drops `__init__.py`.
- Test the real page in a browser before pushing to `main`.

## How it works

1. `candidates()` shortlists builds per set, ER target and style (own damage, or support stat) with a quick formula.
2. The simulator (gcsim) decides by team DPS. Every result is the mean of three fights with quicker and slower timing (`TIMINGS`). `low` is the worst of the three.
3. Near-ties lean to the character's usual set (2%) and to rotations with fewer bursts (0.4% each).
4. The planner (`split`) ranks teams per carry (`rank`: quick builds, then the carry's sets, then support order and bursts), combines teams that share nobody, compares about 36 whole plans with each artifact used once, then fully optimises the best two. The tightest boss picks artifacts first. `bench()` then tries unused characters in the tightest team.
5. `comfort()` scores a plan: the tightest fight counts most.

## Simulator additions (unofficial)

gcsim has no Tsaritsa (`anastasya`), Danica, Silverdawn, Torrents of Spring or Epochal Advent. They were added from game data. **Animation timings, particles and Danica's Will gain are estimates**, so the page marks those teams "Estimate". Check whether gcsim has added them officially, and switch over if so.

Check against record runs with equal strong gear (`tools/bench.py`): players reach about 1.2 to 1.5 times the simulated DPS for Tsaritsa and Flins, 1.6 to 1.8 times for Sandrone with Odette, and 2.3 times for Arlecchino with Citlali (badly undervalued, cause unknown). `carry_factor` in `benchmarks.json` corrects boss times, only for line-ups that were measured.

Boss times are rough. On 30 December 2026 they were checked from zero starting energy against 197 timed Dire clears from stygian.moe (Tsaritsa, Sandrone and Flins, version 7.3), each simulated with the same strong artifacts because the site does not list artifacts.

- **Only wins are posted**, so fitting all clears makes every weak team look about 20% stronger than it is. Judge the tuning on teams the simulator already gives time to spare.
- On those teams the boss settings were right from zero energy (needed correction 1.00 to 1.03), so `bosses.json` did not change. A typical miss is about 10 seconds.
- `Sandrone+Odette` went from 1.25 to 1.05. The boss clears support 0.96 to 1.08. The old value came from DPS records without a boss and made 45% of reliable clears more than 10 seconds too fast.
- Flins has too few reliable clears to judge. Guardian Blade clears suggest he is undervalued there.
- Mavuika, Mualani, Varka, Mizuki, Arlecchino and Wriothesley come out 2 to 5 times too weak against real clears, so never trust their boss times.

## State

Planner rework finished 29 December 2026. The Windows program and the web page (Chrome) both ran full plans on a real roster. No character, weapon, artifact or team set was used twice.

Why the planner used to pick Furina for Tsaritsa: the quick score gave Tsaritsa Marechaussee Hunter in every team, because it counts the set's CRIT Rate as always active. It only works when HP keeps changing, which Furina does, so teams without her were undervalued. The simulator now chooses the carry's set per team (`fit_carries`). `try_pairs()` changes the sets of two characters at once, because one-at-a-time changes cannot swap sets between them.

**Energy:** Stygian Onslaught starts every fight with no energy. gcsim starts with full energy unless told otherwise, and the planner used that until 29 December 2026. `Settings.start` now sets it to 0 for everything (None means full). It matters a lot: a Tsaritsa team on Shellspinner that took 102s from full energy took 216s from zero, because she had 106% ER.

### Best plan known so far

Estimated times from zero energy. The full search finds this plan by itself.

| Boss | Team | Estimate | Recorded clear |
|---|---|---|---|
| Chimeric Shellspinner | Tsaritsa C2, Danica, Alyosha, Diona | 112s | yes, four at C2 (117 to 120s) |
| Glacial Wolf | Flins, Ineffa, Columbina, Sucrose | 110s | yes, low investment |
| Guardian Blade | Sandrone, Yae Miko, Odette, Xilonen | 108s | no (with Alyosha or Danica instead of Xilonen, yes) |

Shellspinner is tight: with 10% less damage it needs a fourth damage window and takes about 132s. The previous plan (Sandrone there, Tsaritsa on Guardian Blade) takes about 141s on Shellspinner with the corrected bonus.

### Working for any account (stage 1, 30 December 2026)

- `Service.suggestions()` gives the lowest level to use and a rough order of on-field characters from the imported account. Nothing is filled in with it.
- `Roster` uses artifacts of level 16 and up, and goes lower (12, 8, 4, 0) if any slot has fewer than 12 pieces.
- `trust` in `benchmarks.json` says how well each carry matches real clears. The page shows it and hides the verdict for undervalued ones.
- Importing another account resets every choice (`fitRoster` in `web/app.js`). A newer export of the same account keeps them.
- `tools/accounts.py` makes test accounts of very different sizes.

### Build limits (stage 2a, 30 December 2026)

- Sent with every job as `limits: {chars: {key: {er, cr, sets, mains, weapon, locks}}, never: [ids]}`; checked in `Service.limits`.
- `Optimizer.make` is the only place that creates a `Member`, so limits, locked weapons and forbidden pieces always apply.
- `reach` in `gto/build.py` is exact: it finds every best trade-off of Energy Recharge and CRIT Rate. `why_not` turns it into a message.
- Limited characters choose artifacts first. `build_plan` holds pieces back when a later team's limits would otherwise become impossible.
- The page remembers locked pieces by their stats, because their numbers change with every export.
- The Energy Recharge in `profiles.py` is only a starting hint. Flins's 112 often ends at 100% in the finished build; set a limit of 110 to make it firm.
- `tools/limits.py` compares the limit logic with brute force on small random accounts.

### What if, playstyles, saved setups (stage 2b, 30 December 2026)

- `asif` (level, cons, auto, skill, burst) changes a character for one team (Compare teams) or everywhere (Build limits). `Optimizer` works on a changed copy of the roster, never the roster itself.
- `play` holds a playstyle per role. `#1` is the second built-in one from `profiles.playstyles`; anything else is shorthand. A chosen playstyle is never tuned away.
- gcsim plays out most conditions itself, so only what it assumes has a switch: Shattering Ice, quest upgrades, enemy energy, starting energy (boss checks always start at zero) and 4-piece effects (`Settings.off`).
- Setups keep weapons by name and artifacts by stats, because their numbers change with every export. `cleanSetup` in `web/app.js` checks everything that comes from a link or file; add new fields there and in `forOthers`, or they are lost.

### Mavuika (stage 3, 30 December 2026)

- New rotation: skill, supports, burst, then five normals and a sprint until the burst ends. Against the old one, team DPS rose 41 to 47% in two full tests with made-up gear.
- `OPTIONAL` in `profiles.py` holds playstyles that are offered but never tried automatically: her held charged attack, and KQM's two charged hits and a dash (5 to 12% above the held one on three real teams). Dash cancels do not explain the gap to real clears.
- Melts are not the cause (1 January 2027). In the logs Sunfell Slice melts 73 to 100% of the time with Citlali, Bennett and Xilonen, and bike hits 0 to 6%, because her Pyro overwrites Cryo that Citlali applies about every 2 seconds. The Iansan, Chevreuse and Ororon clear has no Cryo at all and shows the same gap.
- She is still 2 to 3 times slower than three timed clears, with strong gear and any rotation tried. No game buff was found (wiki change history). Untested idea: players save her burst for the moments a boss is vulnerable, which the boss model does not count.
- The gcsim fork was updated from `f9fe5f2` to `f5fcd806` the same day. Mavuika's bike normals now use the skill level (pull request 3322): +7.7% for a Mavuika with normal attack 6 and skill 10. Seven teams without her moved by about 0.5% or less.

### Tsaritsa's seal (30 December 2026)

- The talent text says normal attacks shorten the Seal of the Blessing of Honor, which unlocks Doom. The model used to wait a fixed 14 seconds. It now uses one player's measurements (gcsim issue 3310): about one five-hit string breaks it. The shared Accolades (CRIT DMG) then end 8 seconds later. Stellar hits shorten the Blessing of Love seal the same way. Doom's Cryo hits now count as Elemental Skill damage.
- Against 83 timed clears her DPS changed by about +3% (median, range about -7% to +24%). The boss tuning still fits, so `bosses.json` and `carry_factor` did not change.
- N3 dash or full N5 strings: too close to call. N5 is about 4% ahead with the estimated spear timings, and N3 dash wins if hits 4 and 5 are about 25% slower than estimated. The tool tries both. Real frame counts would settle it.

### Other undervalued characters (30 December 2026)

The rotations come from the simulator's own example configs, adapted so they run in any team. "Gap" is the median of how much more DPS the real clears needed than the simulator gives, at zero starting energy.

| Character | Clears | Gap before | Gap now | DPS |
|---|---|---|---|---|
| Mualani | 10 | 7.5 | 4.5 | +68% |
| Varka | 16 | 4.2 | 2.4 | +69% |
| Varesa | 2 | 3.7 | 1.5 | +148% |
| Zibai | 2 | 2.8 | 1.3 | +108% |
| Wriothesley | 3 | 4.2 | 2.4 | +74% |
| Mizuki | 27 | 2.2 | 2.0 | +7% |

- Varesa and Zibai moved from "low" to "rough" trust, on two clears each.
- Arlecchino's rotation did not change: the example one (charged attack, then three normals and a dash) was 7% worse on 17 clears. Her gap stays 2.4.
- With identical gear, our loops still give less than hand-written ones for one team: about 0.7 of the DPS for Mualani, 0.8 for Varka and Varesa, 0.9 for Zibai, 0.55 for Mavuika. Hand-written ones time supports for that exact team. Making every support wait for its cooldown did not help in general.

### Automatic tests (stage 4, 30 December 2026)

Run `python tests/run.py` before every merge. It needs Git, and Chrome or Edge, and takes about 70 seconds. It works on a copy with only the files Git would publish, and never uses `data/roster.json` or `data/my_profiles.json`.

- `files.py`: files the page needs (`SRC` in `web/pyworker.js`), files never added to Git, data that does not fit together, and private data.
- `plans.py`: plans for the made-up accounts in `tests/accounts`, with a pretend simulator that always answers the same. Any difference comes from code or data. `tests/expected.json` holds the plans; after an intended change run `python tests/run.py --only plans --accept`. It also checks the rules: nothing used twice, limits kept, no repeated team set. A plan that breaks a rule is never saved.
- `sims.py`: every built-in rotation in the real simulator (Windows).
- `browser.py`: loads a roster in the real page, opens every tab, compares a team, builds three teams, checks shared setups, and compares the web simulator with the Windows one.
- They do not judge whether numbers are realistic, and only use Chrome or Edge. Twelve deliberate faults were tried; all are caught.

### The page (30 December 2026)

- The answer comes first: `planSummary` and `clock` in `web/app.js` show each boss's time against the limit. DPS is secondary.
- `playOrder` lists the steps in words. `inWords` translates shorthand; scripts need a full instruction in `STYLE_NAMES`, starting with the first button, because players follow it literally.
- `toEquip` lists pieces and weapons that must change hands, with ticks kept in `localStorage.moved` until a newer export is loaded.
- `web/example.json` is the made-up account behind “Try a made-up account” (browser version only, so it can never replace a roster on disk).
- The page is meant for computers. The owner does not want phone work.

### General tool, not only Stygian (30 December 2026)

- The owner wants a general tool. Each tab stands on its own: Best build, Best team and Compare teams must not mention Stygian Onslaught or bosses in their choices, results or notes. Everything about it lives in its own tab.
- `opts.fight` is `general` (level 100, 10% resistance, 1 enemy, 100 s) or `own`. `enemy()` in `web/app.js` turns it into settings. In `gto/service.py` a missing `fight` counts as `stygian`, so the tests and older pages behave as before. Three teams always sends `stygian`.
- `Optimizer.best_build` judges one character by team damage. Rival weapons get their own artifacts, fine-tuning and support order, because without that the winner looked about 4 points better than it was. What the character wears now stays if nothing beats it.
- Best team always builds up to two recorded line-ups (`known`), because the quick first rounds dropped Flins with Sucrose, which is his second best. Mavuika and Arlecchino rank highest with Columbina and Ineffa, who then do most of the damage; the page says so under one third.
- `line_ups` in `gto/service.py` suggests a recorded team the account can field. 65 of the owner's 101 characters have none; the page then asks for teammates.
- No tab starts with a team or on-field character filled in (the user asked for this on 1 January 2027). `dropOldDefaults` in `web/app.js` clears the old automatic choices once.
- With no or too few on-field characters chosen, `Optimizer.scout` takes a quick look at everybody who can stay on the field (pairs, trios, then swapping each teammate of the best trio) and `leads` picks who gets the thorough search. Without the swaps Sandrone came out at 169k instead of 228k, because pairs hide trios that only work together.
- Plan teams (`Optimizer.several`, `share`): one to four teams without bosses. The Stygian planner (`split`) is separate. `even` maximises the product of the team DPS, so it compares in percentages. `share` was checked against trying everything (450 random cases) and, with four real lists, against 12 times the effort: same best plan. A simple beam that kept 25 teams per character lost the best plan (weakest team 191k instead of 220k). The quick looks disagree, so the favourite of each is built completely. Recorded line-ups count 3% extra. With Tsaritsa, Sandrone and Flins the weakest team reached 219k and 224k in two runs; `split` with the same goal reached 220k.
- Before you pull (`Service.do_pull`, `borrow`): adds the character or weapon to a copy of the roster at level 90. Both sides get the best artifacts, and for weapons the current team first picks the best weapons it owns. Checked by hiding owned characters (1 January 2027): Odette came back at 306.9k against 306.3k for the real team, and Xilonen at 70.7k against 71.0k once given her real C2 (63.5k at C0). Differences under 3% are shown as the same.
- Upgrades (`Optimizer.upgrades`): every step is simulated with worn gear and an unchanged rotation, so a constellation that allows a better rotation can be worth more than shown. Repeat runs differ by about 0.25%, so gains under 0.5% are not ranked. There is no resin estimate because no reliable source for drops per resin was found.
- The artifact search is partly luck: the same team gave 268k to 282k on repeated runs. `try_bursts` (burst choice together with artifacts) and `from_worn` (a second start from the worn gear) narrowed that to 275k to 281k and keep results from falling below the worn gear. The three-team plan runs without them: the plans came out equal and took much longer. Check changes to the search with several separate runs, because one process caches its simulations.
- Artifacts (`gto/artifacts.py`): `advise` measures what each stat and 4-piece set is worth to the team by simulating small changes (`Worth`), uses that to judge thousands of possible pieces, and simulates the best answers again. The simulator's answer scales or removes the estimate. On the ordinary test account (1 January 2027) the simulated domain gains were 0.9 to 1.5 times the estimate, mostly about 1.0. On well-geared teams gains of about 1% a month are normal and sit close to the noise. The final check also runs each answer with the extra Energy Recharge ignored (`steady`), because a fixed rotation with more energy can fall out of step and look up to 8% worse. Plain hill climbing over a month of random drops found the same gains as the search. Owned pieces that are not worn in the best build carry a handicap, or errors in the estimate pile up.
- `clean` (pieces to use up) is a quick score without simulation. Check after changes: with nobody wearing anything, none of the 200 pieces in ten fully optimised teams was on its list.
- Drop chances: main stats from keqingmains.com/misc/artifacts (version 4.6), substat weights 6/4/3 from community calculators. The unsorted flowers and plumes of a real account fit them. Sources disagree on 5-star pieces per run (1.0 to 1.24), so one is used. `DOMAINS` needs a line for every new artifact domain; sets missing from it are never suggested for farming.
- `Roster.every` holds all 5-star pieces; `Roster.artifacts` only those of level 16 and up, which everything else uses.
- Energy (`gto/energy.py`): worn gear, one fixed rotation. A config starting with `# detail` makes our simulator return every action and all energy (`pkg/teamengine/detail.go`, fixed seeds, one timing) instead of averages; normal simulations are untouched (within 0.04% over 20,000 fights, 1 January 2027). Energy Recharge is swept from 100% to 250% for each character who bursts. `judge` weighs it against the best other substat. In a fixed rotation damage jumps by up to 5% when bursts shift by a moment, so "more" needs extra bursts, a good neighbouring step and a better result than any lower amount, and "less" counts only what the freed substats add. Every recommendation is simulated again with 2,000 fights and dropped under 2%. Alyosha comes out at 220 to 230%, Bennett with Arlecchino at 240%, Flins at 100%.
- Ideas offered for later, not yet chosen by the owner: Spiral Abyss and Imaginarium Theater.

Planned next: faster plans and a season update routine (stage 4).

## Next steps

1. `data/clears.json` misses many clears that stygian.moe has, including the Tsaritsa team above, so the page does not mark it as recorded.
2. Shellspinner is still the tightest fight.
3. Find out why Arlecchino with Citlali is so low, and why Mavuika, Mualani, Varka, Mizuki and Wriothesley still are.

## Tools

Written for a scratch folder at `/root/gc`, so adjust the paths first.

- `tools/smoke.py`: opens the static page in Chrome with Playwright and runs one optimisation. Needs your own export.
- `tools/bench.py` (uses `tools/cal.py`): compares simulated and recorded DPS with equal gear.
- `tools/gendata.py`: regenerates `data/game.json` from checkouts of gcsim and genshin-optimizer.

Building the simulator is described in `README.md`. Add `-trimpath`, and set `CGO_ENABLED=0`.

## Sources

- gcsim: https://github.com/genshinsim/gcsim
- Genshin Optimizer: https://github.com/frzyc/genshin-optimizer
- Stygian Onslaught Boss Matchups: https://docs.google.com/spreadsheets/d/1TGJcI7nKwQ8I-UPG_EFhCJjCrUOT46olmSf_VWt00Vg/
- Timed clears: https://www.stygian.moe/clears
- Record DPS runs and timed clears: https://www.mhydps.cn/ (disallows automated reading, open it in a browser)
