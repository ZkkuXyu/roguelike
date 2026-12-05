"""Monster AI, driven by small pebble scripts under ai_scripts/ — one per
species, each a `decide(dx, dy, dist2, hp_frac, roll)` function returning
an action string: "attack", "advance", "flee", "wander", or "wait".

pebble (claude_folder/pebble) is a scripting language with an embedding
API (pebble::Script); pebble_py (claude_folder/pebble-py) is a thin PyO3
wrapper around it. If that native extension hasn't been built — see the
README — monsters fall back to the simple hardcoded behavior the game
used before scripted AI existed, so the game still runs either way.
"""
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent / "ai_scripts"

try:
    from pebble_py import Script

    _ENABLED = True
except ImportError:
    _ENABLED = False

_cache: dict[str, object] = {}


def available() -> bool:
    return _ENABLED


def _slug(name: str) -> str:
    return name.lower().replace(" ", "_")


def _load(name: str):
    slug = _slug(name)
    if slug in _cache:
        return _cache[slug]
    path = _SCRIPTS_DIR / f"{slug}.pbl"
    script = Script(path.read_text()) if path.exists() else None
    _cache[slug] = script
    return script


def decide(name: str, dx: int, dy: int, dist2: int, hp_frac: float, roll: float) -> str:
    if _ENABLED:
        script = _load(name)
        if script is not None:
            try:
                return script.call("decide", dx, dy, dist2, hp_frac, roll)
            except ValueError:
                pass
    return _fallback(dist2)


def _fallback(dist2: int) -> str:
    """The game's original (pre-scripting) monster behavior: melee if
    adjacent, chase within view radius, otherwise hold position."""
    if dist2 <= 2:
        return "attack"
    if dist2 <= 36:
        return "advance"
    return "wait"
