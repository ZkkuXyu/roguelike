# Terminal Roguelike

A small procedurally-generated dungeon crawler for the terminal, built with Python's `curses`.

> **Built entirely by AI (Claude), and not yet played by a human.** The code, tests, and
> bug fixes in this repo were all written by Claude Code. It has been exercised through
> automated testing — a 26-test pytest suite, scripted playthroughs driving the real
> terminal UI, and input fuzzing (random keys, terminal resizes, Ctrl+C, unusual `TERM`
> settings) — which caught and fixed several real bugs. What it has *not* had is a human
> actually sitting down and playing it. Expect rough edges that automated testing wouldn't
> catch, like balance, feel, or UX issues.

## Getting started

Clone the repo and run it directly — no dependencies beyond Python 3 itself
(it uses the standard library's `curses` module):

```
git clone https://github.com/ZkkuXyu/roguelike.git
cd roguelike
python3 main.py
```

Needs a real terminal (not a piped/non-interactive shell). Pass `--seed` for
a reproducible dungeon:

```
python3 main.py --seed 42
```

## Controls

- Move: arrow keys, `hjkl`, or `wasd`
- Walk into a monster to attack it
- Walk onto an item to pick it up
- `i`: open inventory, then press a number to use/equip that item
- Walk onto `>` to descend to the next (harder) dungeon level
- `q`: quit

## Winning

The dungeon has a bottom: a boss, the Dungeon Lord, guards dungeon level 10.
Defeat it to win. It hits hard, so come prepared with levels, equipment, and
potions from the floors above.

## Structure

- `roguelike/mapgen.py` — random room + corridor dungeon generation
- `roguelike/entities.py` — player, monsters, items
- `roguelike/combat.py` — damage resolution
- `roguelike/game.py` — core game state and rules (no terminal code, fully testable)
- `roguelike/render_curses.py` — terminal rendering and input loop
- `roguelike/scripted_ai.py` + `roguelike/ai_scripts/*.pbl` — monster AI (see below)
- `tests/` — pytest suite for map generation, combat, entities, game logic, and AI

## Monster AI is scripted, not hardcoded

Each monster species' behavior — when it attacks, chases, flees, or just
wanders — is a `decide(dx, dy, dist2, hp_frac, roll)` function written in
[pebble](../pebble), a small language also built in this folder, and run
through [pebble-py](../pebble-py), a PyO3 binding for pebble's embedding
API. The scripts live in `roguelike/ai_scripts/`: `rat.pbl` is skittish and
flees once hurt, `goblin.pbl` is cautious, `orc.pbl` and `troll.pbl` never
flee, and `dungeon_lord.pbl` is the boss. Edit one of those files and
monster behavior changes — no Python or Rust edits needed.

This needs the native `pebble_py` extension built once:

```
cd ../pebble-py
python3 -m venv ../roguelike/.venv   # if you don't already have one
source ../roguelike/.venv/bin/activate
pip install maturin
maturin develop --release
```

If `pebble_py` isn't built, the game still runs — `scripted_ai.py` falls
back to simple hardcoded chase/wander behavior and logs nothing about it,
so this is optional, not a hard dependency.

## Tests

```
python3 -m pytest
```

CI ([`.github/workflows/roguelike-ci.yml`](../.github/workflows/roguelike-ci.yml))
checks out [pebble](../pebble) as a sibling directory, builds `pebble_py`
against it, and runs this suite with scripted AI actually active — not
just the hardcoded fallback — then asserts `scripted_ai.available()` to
make sure of that.
