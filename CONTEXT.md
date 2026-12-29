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
4. The planner (`split`) ranks teams per carry with quick builds, combines teams that share nobody, compares about 30 whole plans with each artifact used once, then fully optimises the best two. The tightest boss picks artifacts first.
5. `comfort()` scores a plan: the tightest fight counts most.

## Simulator additions (unofficial)

gcsim has no Tsaritsa (`anastasya`), Danica, Silverdawn, Torrents of Spring or Epochal Advent. They were added from game data. **Animation timings, particles and Danica's Will gain are estimates**, so the page marks those teams "Estimate". Check whether gcsim has added them officially, and switch over if so.

Check against record runs with equal strong gear (`tools/bench.py`): players reach about 1.2 to 1.5 times the simulated DPS for Tsaritsa and Flins, 1.6 to 1.8 times for Sandrone with Odette, and 2.3 times for Arlecchino with Citlali (badly undervalued, cause unknown). `carry_factor` in `benchmarks.json` corrects boss times, only for line-ups that were measured.

Boss times are rough. When tuned, Tsaritsa and Sandrone teams came out within about 20 seconds of real timed clears. The corrections have changed since, so re-check them.

## State

**`main` (live):** everything above works in the browser version. The Windows program has never been run on Windows by the developer, only the Linux build and the web page were tested.

**Branch `wip/planner` (untested, compiles only):**

- `rank()`: second look at the best 220 teams with every support order, with and without bursts
- `bench()`: after optimising a plan, try every unused character in each support slot of the tightest team
- `TEAM_SETS` and `worn`: the same team set is not given to two teammates
- set names shown as "4-piece" and "2-piece"

## Known problem being fixed

On `main` the planner picked **Furina** in Tsaritsa's Guardian Blade team. That was wrong. The first ranking tries one support order with unoptimised rotations, and support order alone can change a team by 20%, so better teams were dropped early.

Tsaritsa + Yae Miko + two others, optimised with the artifacts left over by the other two teams:

| Other two | Team DPS | Lowest timing | Guardian Blade |
|---|---|---|---|
| Xilonen, Diona | 266k | 257k | 91s |
| Qiqi, Diona | 251k | 248k | 95s |
| Qiqi, Xilonen | 250k | 249k | 95s |
| Fischl, Diona | 227k | 222k | 103s |
| Citlali, Diona | 223k | 218k | 104s |
| Kazuha, Diona | 219k | 213k | 105s |
| **Furina, Diona (what it picked)** | 219k | 218k | 105s |

Why Furina looked good: her skill hits constantly, which keeps Tenacity's ATK buff up, and her HP drain feeds Marechaussee Hunter on Tsaritsa. Her burst adds nothing in the simulation. Diona was wearing two leftover Tenacity pieces, which only give HP. The simulator itself does not stack the four-piece effect.

### Best plan known so far

| Boss | Team | Estimate | Recorded clear |
|---|---|---|---|
| Guardian Blade | Tsaritsa, Yae Miko, Diona, Xilonen | 91s | no |
| Chimeric Shellspinner | Sandrone, Odette, Danica, Alyosha | 107s | yes, low investment |
| Glacial Wolf | Flins, Ineffa, Columbina, Sucrose | 104s | yes, low investment |

Sandrone's time depends on the 1.25 correction. Without it she would be over 120 seconds.

## Next steps

1. Finish `wip/planner`: check that the ranking now finds Xilonen/Diona and Qiqi/Diona above Furina, run a full plan, measure the run time (`main` takes about 5 minutes in the browser), then merge.
2. Shellspinner is now the tightest fight. See whether another split helps it.
3. Find out why Arlecchino with Citlali is so low.
4. Optional: a "gear to swap" checklist showing which pieces to move from whom.
5. Run the Windows version on Windows once.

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
