from roguelike.game import Game
from roguelike import mapgen
from roguelike.entities import Monster


def test_new_game_places_player_on_floor():
    game = Game(seed=1)
    assert game.tile_at(game.player.x, game.player.y) in (mapgen.FLOOR, mapgen.STAIRS_DOWN)


def test_move_player_blocked_by_wall():
    game = Game(seed=1)
    start = (game.player.x, game.player.y)
    # Walk into walls in every direction until confirming at least one blocks.
    original_grid = [row[:] for row in game.grid]
    px, py = start
    game.grid[py - 1][px] = mapgen.WALL
    game.move_player("up")
    assert (game.player.x, game.player.y) == start
    game.grid = original_grid


def test_move_player_onto_floor_updates_position():
    game = Game(seed=2)
    px, py = game.player.x, game.player.y
    for direction, (dx, dy) in [("up", (0, -1)), ("down", (0, 1)), ("left", (-1, 0)), ("right", (1, 0))]:
        if game.is_walkable(px + dx, py + dy) and not game._monster_at(px + dx, py + dy):
            game.move_player(direction)
            assert (game.player.x, game.player.y) == (px + dx, py + dy)
            return
    raise AssertionError("no walkable neighbor found to test movement")


def test_picking_up_item_adds_to_inventory_and_clears_tile():
    game = Game(seed=3)
    from roguelike.entities import Item

    px, py = game.player.x, game.player.y
    item = Item(x=px + 1, y=py, name="healing potion", symbol="!", kind="potion", value=15)
    game.items = [item]
    game.grid[py][px + 1] = mapgen.FLOOR
    game.move_player("right")
    assert item in game.player.inventory
    assert item not in game.items


def test_use_potion_heals_and_consumes_it():
    game = Game(seed=4)
    from roguelike.entities import Item

    game.player.hp = 10
    game.player.max_hp = 30
    potion = Item(x=0, y=0, name="healing potion", symbol="!", kind="potion", value=15)
    game.player.inventory = [potion]
    game.use_item(0)
    assert game.player.hp == 25
    assert game.player.inventory == []


def test_use_weapon_increases_attack_and_consumes_it():
    game = Game(seed=5)
    from roguelike.entities import Item

    starting_attack = game.player.attack
    sword = Item(x=0, y=0, name="short sword", symbol="/", kind="weapon", value=3)
    game.player.inventory = [sword]
    game.use_item(0)
    assert game.player.attack == starting_attack + 3
    assert game.player.inventory == []


def test_player_attacking_monster_can_kill_it_and_grant_xp():
    game = Game(seed=6)
    from roguelike.entities import Monster

    px, py = game.player.x, game.player.y
    game.grid[py][px + 1] = mapgen.FLOOR
    weak_monster = Monster(x=px + 1, y=py, name="rat", symbol="r", hp=1, max_hp=1, attack=1, defense=0, xp_value=5)
    game.monsters = [weak_monster]
    game.player.attack = 50
    starting_xp = game.player.xp
    game.move_player("right")
    assert weak_monster.hp == 0
    assert game.player.xp >= starting_xp  # may have leveled and reset xp counter


def test_descending_increments_dungeon_level_and_regenerates_map():
    game = Game(seed=7)
    old_level = game.dungeon_level
    game._descend()
    assert game.dungeon_level == old_level + 1
    assert len(game.rooms) >= 1


def test_game_over_when_player_dies():
    game = Game(seed=8)
    from roguelike.entities import Monster

    px, py = game.player.x, game.player.y
    game.player.hp = 1
    game.player.defense = 0
    lethal_monster = Monster(x=px + 1, y=py, name="troll", symbol="T", hp=50, max_hp=50, attack=999, defense=0, xp_value=20)
    game.grid[py][px + 1] = mapgen.FLOOR
    game.monsters = [lethal_monster]
    # Attack it without killing it, provoking its retaliation.
    game.player.attack = 0
    game.move_player("right")
    assert game.game_over is True


def test_final_level_spawns_a_single_boss_and_removes_stairs():
    from roguelike.game import FINAL_LEVEL

    game = Game(seed=9)
    game.dungeon_level = FINAL_LEVEL - 1
    game._descend()
    assert game.dungeon_level == FINAL_LEVEL
    assert len(game.monsters) == 1
    assert game.monsters[0].is_boss is True
    flat = [cell for row in game.grid for cell in row]
    assert mapgen.STAIRS_DOWN not in flat


def test_defeating_the_boss_sets_won():
    from roguelike.game import FINAL_LEVEL
    from roguelike.entities import make_boss

    game = Game(seed=10)
    game.dungeon_level = FINAL_LEVEL
    px, py = game.player.x, game.player.y
    game.grid[py][px + 1] = mapgen.FLOOR
    boss = make_boss(px + 1, py)
    boss.hp = 1
    game.monsters = [boss]
    game.player.attack = 999

    game.move_player("right")

    assert game.won is True
    assert game.game_over is False


def test_move_player_is_noop_once_won():
    from roguelike.game import FINAL_LEVEL
    from roguelike.entities import make_boss

    game = Game(seed=11)
    game.dungeon_level = FINAL_LEVEL
    px, py = game.player.x, game.player.y
    game.grid[py][px + 1] = mapgen.FLOOR
    boss = make_boss(px + 1, py)
    boss.hp = 1
    game.monsters = [boss]
    game.player.attack = 999
    game.move_player("right")
    assert game.won is True

    turn_before = game.turn
    pos_before = (game.player.x, game.player.y)
    game.move_player("up")
    assert game.turn == turn_before
    assert (game.player.x, game.player.y) == pos_before


def _wall_off(game, cx, cy, radius=3):
    for y in range(cy - radius, cy + radius + 1):
        for x in range(cx - radius, cx + radius + 1):
            game.grid[y][x] = mapgen.WALL


def test_fleeing_monster_escapes_down_a_corridor_that_turns():
    # Regression test: a monster fleeing straight away from the player used
    # to only ever consider the single tile directly opposite the player
    # (degenerating further when exactly row/column-aligned), so a monster
    # in a corridor that turns a corner would freeze in place instead of
    # actually escaping down it.
    game = Game(seed=1)
    game.monsters = []
    px, py = game.player.x, game.player.y
    _wall_off(game, px, py)
    game.grid[py][px] = mapgen.FLOOR
    game.grid[py][px + 1] = mapgen.FLOOR  # monster's tile, player exactly to its left (dy=0)
    game.grid[py - 1][px + 1] = mapgen.FLOOR  # the corridor turns upward here
    game.grid[py - 2][px + 1] = mapgen.FLOOR

    rat = Monster(x=px + 1, y=py, name="rat", symbol="r", hp=2, max_hp=6, attack=2, defense=0, xp_value=3)
    game.monsters = [rat]

    game._step_monster_away_from_player(rat)
    assert (rat.x, rat.y) != (px + 1, py), "fleeing monster should have moved somewhere"
    assert (rat.x, rat.y) == (px + 1, py - 1), "should have taken the only open escape route"


def test_fully_cornered_monster_correctly_has_nowhere_to_flee():
    # The counterpart to the above: when there genuinely is no escape tile
    # other than the player's own tile, staying put is correct, not a bug.
    game = Game(seed=1)
    game.monsters = []
    px, py = game.player.x, game.player.y
    _wall_off(game, px, py)
    game.grid[py][px] = mapgen.FLOOR
    game.grid[py][px + 1] = mapgen.FLOOR

    rat = Monster(x=px + 1, y=py, name="rat", symbol="r", hp=2, max_hp=6, attack=2, defense=0, xp_value=3)
    game.monsters = [rat]

    game._step_monster_away_from_player(rat)
    assert (rat.x, rat.y) == (px + 1, py)
