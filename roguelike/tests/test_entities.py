from roguelike.entities import Player


def make_player(**overrides):
    base = dict(x=0, y=0, name="you", symbol="@", hp=30, max_hp=30, attack=5, defense=1)
    base.update(overrides)
    return Player(**base)


def test_gain_xp_without_leveling():
    player = make_player(xp=0, xp_to_next=20)
    messages = player.gain_xp(5)
    assert player.xp == 5
    assert player.level == 1
    assert len(messages) == 1


def test_gain_xp_triggers_level_up():
    player = make_player(xp=0, xp_to_next=20, max_hp=30, hp=10, attack=5, defense=1)
    player.gain_xp(25)
    assert player.level == 2
    assert player.hp == player.max_hp  # fully healed on level up
    assert player.max_hp == 40
    assert player.attack == 7
    assert player.defense == 2


def test_gain_xp_can_cascade_multiple_levels():
    player = make_player(xp=0, xp_to_next=10, max_hp=30, hp=30)
    player.gain_xp(100)
    assert player.level >= 3
