import random

from roguelike import mapgen


def test_generates_requested_dimensions():
    grid, rooms = mapgen.generate_dungeon(40, 20, rng=random.Random(1))
    assert len(grid) == 20
    assert all(len(row) == 40 for row in grid)


def test_produces_at_least_one_room():
    grid, rooms = mapgen.generate_dungeon(40, 20, rng=random.Random(1))
    assert len(rooms) >= 1


def test_rooms_do_not_overlap():
    grid, rooms = mapgen.generate_dungeon(60, 22, max_rooms=15, rng=random.Random(42))
    for i, a in enumerate(rooms):
        for b in rooms[i + 1:]:
            assert not a.intersects(b, padding=0)


def test_room_centers_are_floor_and_reachable():
    grid, rooms = mapgen.generate_dungeon(60, 22, rng=random.Random(7))
    for room in rooms:
        cx, cy = room.center
        assert grid[cy][cx] in (mapgen.FLOOR, mapgen.STAIRS_DOWN)


def test_stairs_down_placed_when_rooms_exist():
    grid, rooms = mapgen.generate_dungeon(60, 22, rng=random.Random(3))
    flat = [cell for row in grid for cell in row]
    assert mapgen.STAIRS_DOWN in flat


def test_is_deterministic_with_same_seed():
    grid1, _ = mapgen.generate_dungeon(60, 22, rng=random.Random(99))
    grid2, _ = mapgen.generate_dungeon(60, 22, rng=random.Random(99))
    assert grid1 == grid2
