import pytest

from roguelike import scripted_ai

VALID_ACTIONS = {"attack", "advance", "flee", "wander", "wait"}
SPECIES = ["rat", "goblin", "orc", "troll", "Dungeon Lord"]


@pytest.mark.parametrize("name", SPECIES)
def test_decide_always_returns_a_known_action(name):
    for dist2 in (0, 2, 10, 36, 100):
        for hp_frac in (1.0, 0.5, 0.1):
            for roll in (0.0, 0.5, 0.99):
                action = scripted_ai.decide(name, 1, 0, dist2, hp_frac, roll)
                assert action in VALID_ACTIONS


def test_unknown_species_falls_back_instead_of_raising():
    assert scripted_ai.decide("unknown creature", 1, 0, 0, 1.0, 0.0) in VALID_ACTIONS


def test_adjacent_and_healthy_prefers_attack_over_fleeing():
    # Every species should be willing to fight at full health when the
    # player is right next to it, scripted or not.
    for name in SPECIES:
        assert scripted_ai.decide(name, 1, 0, 2, 1.0, 0.99) == "attack"


@pytest.mark.skipif(not scripted_ai.available(), reason="pebble_py native extension not built")
class TestScriptedPersonalities:
    """These only hold with the real pebble scripts loaded — the generic
    fallback used when pebble_py isn't built doesn't flee or wander."""

    def test_rat_flees_when_hurt_and_cornered(self):
        assert scripted_ai.decide("rat", 1, 0, 2, 0.3, 0.0) == "flee"

    def test_orc_never_flees_even_near_death(self):
        assert scripted_ai.decide("orc", 1, 0, 2, 0.01, 0.0) == "attack"

    def test_troll_ignores_distant_player(self):
        assert scripted_ai.decide("troll", 10, 0, 100, 1.0, 0.0) == "wait"

    def test_boss_advances_from_far_away_when_badly_hurt(self):
        assert scripted_ai.decide("Dungeon Lord", 7, 0, 49, 0.1, 0.99) == "advance"
