import random

from roguelike.combat import resolve_attack
from roguelike.entities import Monster, Player


def make_player(**overrides):
    base = dict(x=0, y=0, name="you", symbol="@", hp=30, max_hp=30, attack=5, defense=1)
    base.update(overrides)
    return Player(**base)


def make_monster(**overrides):
    base = dict(x=0, y=0, name="rat", symbol="r", hp=6, max_hp=6, attack=2, defense=0)
    base.update(overrides)
    return Monster(**base)


def test_damage_is_at_least_one_even_vs_high_defense():
    attacker = make_player(attack=1)
    defender = make_monster(defense=100, hp=10)
    damage, _ = resolve_attack(attacker, defender, rng=random.Random(0))
    assert damage >= 1


def test_damage_reduces_defender_hp():
    attacker = make_player(attack=5)
    defender = make_monster(defense=0, hp=10)
    damage, _ = resolve_attack(attacker, defender, rng=random.Random(0))
    assert defender.hp == 10 - damage


def test_defender_hp_never_drops_below_zero():
    attacker = make_player(attack=999)
    defender = make_monster(defense=0, hp=5)
    resolve_attack(attacker, defender, rng=random.Random(0))
    assert defender.hp == 0


def test_reports_death_when_hp_reaches_zero():
    attacker = make_player(attack=999)
    defender = make_monster(defense=0, hp=5)
    _, died = resolve_attack(attacker, defender, rng=random.Random(0))
    assert died is True
    assert defender.alive is False


def test_reports_alive_when_hp_remains():
    attacker = make_player(attack=1)
    defender = make_monster(defense=0, hp=100)
    _, died = resolve_attack(attacker, defender, rng=random.Random(0))
    assert died is False
