"""Core game state and rules. No terminal/rendering code lives here, so it
can be driven and tested headlessly."""
import random

from . import mapgen, scripted_ai
from .combat import resolve_attack
from .entities import Player, make_boss, make_item, make_monster

MAP_WIDTH = 60
MAP_HEIGHT = 22
VIEW_RADIUS = 6
FINAL_LEVEL = 10

DIRECTIONS = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}


class Game:
    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)
        self.dungeon_level = 1
        self.turn = 0
        self.messages: list[str] = []
        self.game_over = False
        self.won = False
        self.explored: set[tuple[int, int]] = set()

        self.player = Player(
            x=0, y=0, name="you", symbol="@",
            hp=30, max_hp=30, attack=5, defense=1, color="white",
        )
        self._new_level()

    # -- setup -----------------------------------------------------------
    def _new_level(self):
        self.grid, self.rooms = mapgen.generate_dungeon(
            MAP_WIDTH, MAP_HEIGHT, rng=self.rng
        )
        self.monsters = []
        self.items = []
        self.explored = set()

        start_room = self.rooms[0]
        self.player.x, self.player.y = start_room.center
        stairs_pos = self._find_stairs()

        num_monsters = min(3 + self.dungeon_level, 12)
        num_items = 3 + self.rng.randint(0, 3)

        for room in self.rooms[1:]:
            if self.rng.random() < 0.8 and len(self.monsters) < num_monsters:
                mx, my = self._random_floor_in_room(room)
                if (mx, my) != stairs_pos:
                    self.monsters.append(make_monster(mx, my, self.dungeon_level, self.rng))
            if self.rng.random() < 0.5 and len(self.items) < num_items:
                ix, iy = self._random_floor_in_room(room)
                if (ix, iy) != stairs_pos and not self._monster_at(ix, iy):
                    self.items.append(make_item(ix, iy, self.rng))

        if self.dungeon_level >= FINAL_LEVEL:
            self.monsters = []
            if stairs_pos is not None:
                self.grid[stairs_pos[1]][stairs_pos[0]] = mapgen.FLOOR
            boss_room = self.rooms[-1]
            bx, by = boss_room.center
            self.monsters.append(make_boss(bx, by))
            self.log("A monstrous presence blocks the way forward...")

    def _find_stairs(self):
        for y, row in enumerate(self.grid):
            for x, cell in enumerate(row):
                if cell == mapgen.STAIRS_DOWN:
                    return (x, y)
        return None

    def _random_floor_in_room(self, room):
        x = self.rng.randint(room.x, room.x2)
        y = self.rng.randint(room.y, room.y2)
        return x, y

    # -- queries -----------------------------------------------------------
    def tile_at(self, x, y):
        if 0 <= y < len(self.grid) and 0 <= x < len(self.grid[0]):
            return self.grid[y][x]
        return mapgen.WALL

    def is_walkable(self, x, y):
        return self.tile_at(x, y) != mapgen.WALL

    def _monster_at(self, x, y):
        for m in self.monsters:
            if m.alive and m.x == x and m.y == y:
                return m
        return None

    def _item_at(self, x, y):
        for it in self.items:
            if it.x == x and it.y == y:
                return it
        return None

    def visible_tiles(self) -> set[tuple[int, int]]:
        """Simple radius-based visibility (no line-of-sight occlusion)."""
        px, py = self.player.x, self.player.y
        visible = set()
        r = VIEW_RADIUS
        for y in range(py - r, py + r + 1):
            for x in range(px - r, px + r + 1):
                if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                    visible.add((x, y))
        self.explored |= visible
        return visible

    def log(self, message: str):
        self.messages.append(message)
        if len(self.messages) > 200:
            self.messages = self.messages[-200:]

    # -- actions -----------------------------------------------------------
    def move_player(self, direction: str):
        if self.game_over or self.won:
            return
        dx, dy = DIRECTIONS[direction]
        self._act_player(dx, dy)
        if not self.game_over and not self.won:
            self._monsters_take_turn()
            self.turn += 1

    def _act_player(self, dx, dy):
        target_x, target_y = self.player.x + dx, self.player.y + dy

        monster = self._monster_at(target_x, target_y)
        if monster is not None:
            self._player_attacks(monster)
            return

        if not self.is_walkable(target_x, target_y):
            return

        self.player.x, self.player.y = target_x, target_y

        item = self._item_at(target_x, target_y)
        if item is not None:
            self._pick_up(item)

        if self.tile_at(target_x, target_y) == mapgen.STAIRS_DOWN:
            self._descend()

    def _player_attacks(self, monster):
        damage, died = resolve_attack(self.player, monster, self.rng)
        self.log(f"You hit the {monster.name} for {damage}.")
        if died:
            if monster.is_boss:
                self.log(f"The {monster.name} falls!")
                self.log("You have conquered the dungeon. You win!")
                self.won = True
                return
            self.log(f"The {monster.name} dies!")
            for message in self.player.gain_xp(monster.xp_value):
                self.log(message)

    def _pick_up(self, item):
        self.player.inventory.append(item)
        self.items.remove(item)
        self.log(f"You pick up a {item.name}.")

    def use_item(self, index: int):
        if not (0 <= index < len(self.player.inventory)):
            return
        item = self.player.inventory[index]
        if item.kind == "potion":
            healed = min(item.value, self.player.max_hp - self.player.hp)
            self.player.hp += healed
            self.log(f"You drink the {item.name} and heal {healed} HP.")
            self.player.inventory.pop(index)
        elif item.kind == "weapon":
            self.player.attack += item.value
            self.log(f"You wield the {item.name} (+{item.value} ATK).")
            self.player.inventory.pop(index)
        elif item.kind == "armor":
            self.player.defense += item.value
            self.log(f"You don the {item.name} (+{item.value} DEF).")
            self.player.inventory.pop(index)

    def _descend(self):
        self.dungeon_level += 1
        self.log(f"You descend to level {self.dungeon_level}.")
        self._new_level()

    def _monsters_take_turn(self):
        for monster in self.monsters:
            if not monster.alive:
                continue
            dx = self.player.x - monster.x
            dy = self.player.y - monster.y
            dist2 = dx * dx + dy * dy
            hp_frac = monster.hp / monster.max_hp if monster.max_hp else 0.0
            action = scripted_ai.decide(monster.name, dx, dy, dist2, hp_frac, self.rng.random())

            if action == "attack" and dist2 <= 2:
                damage, died = resolve_attack(monster, self.player, self.rng)
                self.log(f"The {monster.name} hits you for {damage}.")
                if died:
                    self.log("You die...")
                    self.game_over = True
                    return
            elif action == "flee":
                self._step_monster_away_from_player(monster)
            elif action == "advance":
                self._step_monster_toward_player(monster)
            elif action == "wander":
                self._step_monster_random(monster)
            # "wait", or "attack" called from out of range: no-op this turn.

    def _step_monster_toward_player(self, monster):
        dx = (self.player.x > monster.x) - (self.player.x < monster.x)
        dy = (self.player.y > monster.y) - (self.player.y < monster.y)
        candidates = [(monster.x + dx, monster.y + dy), (monster.x + dx, monster.y), (monster.x, monster.y + dy)]
        for nx, ny in candidates:
            if (nx, ny) == (monster.x, monster.y):
                continue
            if self.is_walkable(nx, ny) and not self._monster_at(nx, ny) and (nx, ny) != (self.player.x, self.player.y):
                monster.x, monster.y = nx, ny
                return

    def _step_monster_away_from_player(self, monster):
        dx = (monster.x > self.player.x) - (monster.x < self.player.x)
        dy = (monster.y > self.player.y) - (monster.y < self.player.y)
        # Biased toward directly away from the player, but when dx or dy is
        # 0 (player exactly aligned on a row/column) these three candidates
        # degenerate to a single tile, missing a perpendicular escape route
        # down a corridor that turns - so always fall back to trying every
        # cardinal direction rather than freezing in place.
        candidates = [
            (monster.x + dx, monster.y + dy),
            (monster.x + dx, monster.y),
            (monster.x, monster.y + dy),
            (monster.x, monster.y - 1),
            (monster.x, monster.y + 1),
            (monster.x - 1, monster.y),
            (monster.x + 1, monster.y),
        ]
        for nx, ny in candidates:
            if (nx, ny) == (monster.x, monster.y):
                continue
            if self.is_walkable(nx, ny) and not self._monster_at(nx, ny) and (nx, ny) != (self.player.x, self.player.y):
                monster.x, monster.y = nx, ny
                return

    def _step_monster_random(self, monster):
        dx, dy = self.rng.choice([(0, 1), (0, -1), (1, 0), (-1, 0)])
        nx, ny = monster.x + dx, monster.y + dy
        if self.is_walkable(nx, ny) and not self._monster_at(nx, ny) and (nx, ny) != (self.player.x, self.player.y):
            monster.x, monster.y = nx, ny
