"""Combat resolution between two entities."""
import random

from .entities import Entity


def resolve_attack(attacker: Entity, defender: Entity, rng: random.Random | None = None) -> tuple[int, bool]:
    """Apply damage from attacker to defender in place. Returns (damage, defender_died)."""
    rng = rng or random.Random()
    variance = rng.randint(-1, 2)
    damage = max(1, attacker.attack - defender.defense + variance)
    defender.hp = max(0, defender.hp - damage)
    return damage, not defender.alive
