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
- Shattering Ice (Cryo resonance CRIT Rate) is off by default because it is rarely active.
- Flins needs only 110 to 115% ER.
- All character quests are done, so quest passives are active.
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
| `engine/source/changes.patch` | All changes to gcsim commit `f9fe5f2` |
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

Boss times are rough. When tuned, Tsaritsa and Sandrone teams came out within about 20 seconds of real timed clears. The corrections have changed since, so re-check them.

## State

Planner rework finished 29 December 2026. The Windows program and the web page (Chrome) both ran full plans on a real roster. No character, weapon, artifact or team set was used twice.

Why the planner used to pick Furina for Tsaritsa: the quick score gave Tsaritsa Marechaussee Hunter in every team, because it counts the set's CRIT Rate as always active. It only works when HP keeps changing, which Furina does, so teams without her were undervalued. The simulator now chooses the carry's set per team (`fit_carries`). `try_pairs()` changes the sets of two characters at once, because one-at-a-time changes cannot swap sets between them.

**Energy:** Stygian Onslaught starts every fight with no energy. gcsim starts with full energy unless told otherwise, and the planner used that until 29 December 2026. `Settings.start` now sets it to 0 for everything (None means full). It matters a lot: a Tsaritsa team on Shellspinner that took 102s from full energy took 216s from zero, because she had 106% ER.

### Best plan known so far

Estimated times from zero energy. The full search finds this plan by itself.

| Boss | Team | Estimate | Recorded clear |
|---|---|---|---|
| Chimeric Shellspinner | Sandrone, Odette, Danica, Alyosha | 114s | yes, low investment |
| Glacial Wolf | Flins, Ineffa, Columbina, Sucrose | 108s | yes, low investment |
| Guardian Blade | Tsaritsa, Yae Miko, Diona, Xilonen | 99s | no |

Shellspinner is tight: 120s with the worst timing, about 134s with 10% less damage, and 146s without the 1.25 Sandrone correction.

## Next steps

1. Check the boss time estimates again. `break_seconds`, `window`, `burst_bonus` and `carry_factor` were tuned with full starting energy, so times are probably a little too long now.
2. Shellspinner is still the tightest fight.
3. Find out why Arlecchino with Citlali is so low.
4. Optional: a "gear to swap" checklist showing which pieces to move from whom.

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
