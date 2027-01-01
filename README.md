# Genshin Team Optimizer

Simulates teams from your own roster and artifacts, and tells you which team with which sets does the most damage. It runs in your browser or on your PC, and your data stays with you.

## Use it in the browser

Open **https://madham97.github.io/genshin-team-optimizer/**. Nothing to install. Your roster stays in your browser and is never uploaded. The first visit downloads about 21 MB, and simulations are about 7 times slower than on Windows, so a full three-team plan takes a few minutes on a fast PC.

## Or run it on Windows (faster)

1. Install Python 3.8 or newer from python.org if you do not have it. Tick "Add Python to PATH". No extra packages are needed.
2. Download this repository (Code, then Download ZIP), unpack it and double-click `Start Team Optimizer.bat`, or run `python app.py`. It opens in your browser.

## Load your characters

In Genshin Optimizer go to Settings, then Database, then Download. Drop that file on the page. Export again whenever your gear changes.

## What it does

| Page | Use it for |
|---|---|
| Best build | The best weapon and artifacts you own for one character in their team, next to what they wear now and your other weapons and sets |
| Best team | The strongest teams in your roster, or the best partners for one character you pick |
| Plan teams | One to four teams at once that share no characters, weapons or artifacts. Choose the main damage dealers, or leave that to the tool |
| Compare teams | Building your own teams and ranking them. Choose best artifacts or equipped ones, and change weapon, set or rotation per character |
| Before you pull | How much a character or weapon you do not own would add to one of your teams, or the best team around a new character |
| Upgrades | Which level, talent, weapon level, artifact level, constellation or refinement adds the most damage to a team, and what it costs |
| Artifacts | Which spare pieces to level for a team, which domain adds the most after a week or a month of farming, and which 5-star pieces none of your characters need |
| Energy | How much Energy Recharge everyone in a team needs, where their energy comes from, and the rotation second by second |
| Stygian Onslaught | Three teams with no shared characters, weapons or artifacts, each matched to a Dire boss, and recorded 7.3 clears you own the characters for |
| Settings | Ping, energy and which effects count |

Wherever you build or compare teams you choose the fight: general damage or your own enemy (level, resistance per element, number of enemies, length). Stygian Onslaught is a separate tab with its own boss times.

Artifacts at level 16 and higher are used, or lower ones too if your account has few. Flower to circlet, main stats and substats all count. Off-field characters are tried with damage builds and support builds, and the highest simulated team DPS decides.

## How far to trust it

- DPS comes from [gcsim](https://github.com/genshinsim/gcsim) (AGPL-3.0). Use it to compare teams. It is not the exact number you will see in game.
- Tsaritsa, Danica, Silverdawn, Torrents of Spring and Epochal Advent are not in gcsim. They were added from game data with estimated animation timing and energy, and are marked "Estimate". Against recorded runs, Tsaritsa's teams come out in line with fully modelled ones.
- Against record runs on mhydps.cn with equal gear, strong players reach about 1.3 to 1.5 times the simulated DPS. `data/benchmarks.json` holds those runs and the small per-carry corrections used for boss times.
- Boss times are rough. For Tsaritsa and Sandrone teams they come out within about 20 seconds of real timed clears. Every on-field character is labelled on the page: Checked, Rough, Undervalued or Not checked. Do not use boss times for the undervalued ones.
- Kachina, Lohen, Mitya, Nefer, Somnia, Valeriy and Vesna have no simulator model, so they cannot be used.
- Mavuika uses normal attacks and sprints during her burst. You can choose a held charged attack under Build limits, but the tool never picks it by itself.

## Build limits

Under Build limits you can set rules per character: lowest Energy Recharge and CRIT Rate, allowed 4-piece sets and main stats, a locked weapon and locked artifacts. You can also mark artifacts nobody may use. The limits are firm. If one cannot be met, you are told which and how far your artifacts reach.

You can also choose how a character is played, and try what-if levels, constellations and talents. Results that use a what-if are marked.

## Saved setups

Under Saved setups you can keep teams, limits and settings, save them as a file, or share a link. A shared link holds teams, limits, playstyles and fight settings. It does not hold your roster, locked gear or what-if levels. Raw simulator code in a link is left out.

## Things you can edit

| File | What |
|---|---|
| `data/bosses.json` | Boss HP, resistances and shield times. Update this each season |
| `data/clears.json` | Recorded clears |
| `data/benchmarks.json` | Record DPS runs and per-carry corrections |
| `data/my_profiles.json` | Create it to change how a character is played, for example `{"Flins": {"er": 115, "carry": "! E N1 E Q N4"}}` |
| `gto/profiles.py` | The built-in rotations, stat priorities and sets, with the shorthand explained at the top |

`python app.py --workers 8` limits how many CPU threads it uses. By default it uses all but two.

## Testing changes

`python tests/run.py` checks everything in about a minute with made-up accounts. It needs Git, and Chrome or Edge. If you changed the plans on purpose, add `--only plans --accept` once to save them as the new expected ones.

## Building the simulator

`engine/source/changes.patch` holds every change to [gcsim](https://github.com/genshinsim/gcsim) commit f5fcd806 (30 December 2026). Apply it to a checkout with `git apply`, then:

```
go build -o teamengine.exe ./cmd/teamengine
GOOS=js GOARCH=wasm go build -pgo=cmd/wasm/default.pgo -ldflags="-s -w" -o sim.wasm ./cmd/teamwasm   # then gzip it to engine/web/sim.wasm.gz
```

## Licence and credits

AGPL-3.0, the same as gcsim, which does the simulating. `vendor/pyodide` is [Pyodide](https://github.com/pyodide/pyodide) (MPL-2.0), and `engine/web/wasm_exec.js` comes from Go (BSD). Character data comes from [Genshin Optimizer](https://github.com/frzyc/genshin-optimizer) (MIT). Recorded clears and runs come from the Stygian Onslaught Boss Matchups sheet and mhydps.cn.

This is a fan project and is not affiliated with HoYoverse.
