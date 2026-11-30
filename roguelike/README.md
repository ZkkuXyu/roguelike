# Terminal Roguelike

A small procedurally-generated dungeon crawler for the terminal, built with Python's `curses`.

## Run

```
python3 main.py
# or with a fixed dungeon seed:
python3 main.py --seed 42
```

## Controls

- Move: arrow keys, `hjkl`, or `wasd`
- Walk into a monster to attack it
- Walk onto an item to pick it up
- `i`: open inventory, then press a number to use/equip that item
- Walk onto `>` to descend to the next (harder) dungeon level
- `q`: quit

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
