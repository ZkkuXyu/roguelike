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
- `tests/` — pytest suite for map generation, combat, entities, and game logic

## Tests

```
python3 -m pytest
```
