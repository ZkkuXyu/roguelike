"""Procedural dungeon generation: random rooms connected by corridors."""
import random
from dataclasses import dataclass

WALL = "#"
FLOOR = "."
STAIRS_DOWN = ">"


@dataclass
class Room:
    x: int
    y: int
    w: int
    h: int

    @property
    def x2(self):
        return self.x + self.w - 1

    @property
    def y2(self):
        return self.y + self.h - 1

    @property
    def center(self):
        return (self.x + self.w // 2, self.y + self.h // 2)

    def intersects(self, other: "Room", padding: int = 1) -> bool:
        return (
            self.x - padding <= other.x2
            and self.x2 + padding >= other.x
            and self.y - padding <= other.y2
            and self.y2 + padding >= other.y
        )


def _carve_room(grid, room: Room):
    for y in range(room.y, room.y2 + 1):
        for x in range(room.x, room.x2 + 1):
            grid[y][x] = FLOOR


def _carve_h_tunnel(grid, x1, x2, y):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        grid[y][x] = FLOOR


def _carve_v_tunnel(grid, y1, y2, x):
    for y in range(min(y1, y2), max(y1, y2) + 1):
        grid[y][x] = FLOOR


def generate_dungeon(
    width: int,
    height: int,
    max_rooms: int = 12,
    room_min_size: int = 4,
    room_max_size: int = 8,
    rng: random.Random | None = None,
):
    """Returns (grid, rooms). grid is a list of lists of single-char tiles."""
    rng = rng or random.Random()
    grid = [[WALL for _ in range(width)] for _ in range(height)]
    rooms: list[Room] = []

    for _ in range(max_rooms):
        w = rng.randint(room_min_size, room_max_size)
        h = rng.randint(room_min_size, room_max_size)
        x = rng.randint(1, max(1, width - w - 2))
        y = rng.randint(1, max(1, height - h - 2))
        new_room = Room(x, y, w, h)

        if any(new_room.intersects(r) for r in rooms):
            continue

        _carve_room(grid, new_room)

        if rooms:
            prev_x, prev_y = rooms[-1].center
            new_x, new_y = new_room.center
            if rng.random() < 0.5:
                _carve_h_tunnel(grid, prev_x, new_x, prev_y)
                _carve_v_tunnel(grid, prev_y, new_y, new_x)
            else:
                _carve_v_tunnel(grid, prev_y, new_y, prev_x)
                _carve_h_tunnel(grid, prev_x, new_x, new_y)

        rooms.append(new_room)

    if rooms:
        sx, sy = rooms[-1].center
        grid[sy][sx] = STAIRS_DOWN

    return grid, rooms
