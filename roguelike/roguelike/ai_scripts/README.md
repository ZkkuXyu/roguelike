# Monster AI scripts

Each file here is a [pebble](../../../pebble) script defining one
species' behavior, loaded and run by `roguelike/scripted_ai.py` through
[pebble-py](../../../pebble-py). The filename (minus `.pbl`) must match the
monster's `name` from `entities.py`, lowercased with spaces turned to
underscores — e.g. `"Dungeon Lord"` → `dungeon_lord.pbl`.

Every script must define a top-level function with this signature:

```
let decide = fn(dx, dy, dist2, hp_frac, roll) {
    # ... return one of: "attack", "advance", "flee", "wander", "wait"
}
```

Arguments, all supplied by the game each turn:

- `dx`, `dy` — the player's position minus the monster's (not normalized;
  e.g. `3, -2` means the player is 3 tiles east, 2 tiles north).
- `dist2` — squared distance to the player (`dx*dx + dy*dy`), so `dist2 <=
  2` means adjacent (including diagonals), and e.g. `dist2 <= 36` is
  "within 6 tiles" — compare against squares, not distance directly.
- `hp_frac` — the monster's own `hp / max_hp`, from `1.0` down to `0.0`.
- `roll` — a fresh `Random().random()` float in `[0, 1)` from the game's
  own seeded RNG, for scripts that want probabilistic behavior without
  needing their own random source (pebble has none).

Return value — one of five action strings, anything else is a no-op:

- `"attack"` — only takes effect if `dist2 <= 2`; otherwise ignored.
- `"advance"` — step one tile toward the player.
- `"flee"` — step one tile away from the player.
- `"wander"` — step one tile in a random direction.
- `"wait"` — do nothing this turn.

A missing or broken script falls back to `scripted_ai._fallback`: melee if
adjacent, chase within 6 tiles, otherwise hold position.
