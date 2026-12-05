# roguelike (and friends)

This repo holds a few small, separate projects built side by side:

- **[`roguelike/`](roguelike)** — a terminal dungeon crawler (Python +
  curses): procedural dungeons, turn-based combat, leveling, items, and a
  boss at the bottom. Monster AI is scripted in pebble — see below.
- **[`catalog/`](catalog)** — a reading-list web app (Rust: Axum +
  SQLite), with a scriptable smart-filter endpoint, also via pebble.
- **[`pebble-py/`](pebble-py)** — PyO3 bindings that expose pebble's
  embedding API to Python; this is how `roguelike` calls pebble scripts.
- **pebble** — a small scripting language (tree-walking interpreter +
  bytecode VM) with an embedding API, used by both of the above. It's its
  own repo: [github.com/ZkkuXyu/pebble](https://github.com/ZkkuXyu/pebble),
  checked out locally as a `pebble/` sibling folder — not part of this
  repo's history.

Each project has its own README with specifics (setup, API, tests). None
of them depend on each other except through pebble: `catalog` embeds it
directly as a Rust crate, `roguelike` reaches it through `pebble-py`.

> Built with Claude Code; see each project's README for details on how
> it's been tested.
