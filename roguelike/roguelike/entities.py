"""Entities: the player, monsters, and items."""
from dataclasses import dataclass, field


@dataclass
class Entity:
    x: int
    y: int
    name: str
    symbol: str
    hp: int
    max_hp: int
    attack: int
    defense: int
    color: str = "white"

    @property
    def alive(self) -> bool:
        return self.hp > 0


@dataclass
class Player(Entity):
    inventory: list = field(default_factory=list)
    level: int = 1
    xp: int = 0
    xp_to_next: int = 20

    def gain_xp(self, amount: int) -> list[str]:
        messages = [f"You gain {amount} XP."]
        self.xp += amount
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self.max_hp += 10
            self.hp = self.max_hp
            self.attack += 2
            self.defense += 1
            self.xp_to_next = int(self.xp_to_next * 1.5)
            messages.append(
                f"You feel stronger! Level {self.level} "
                f"(HP {self.max_hp}, ATK {self.attack}, DEF {self.defense})."
            )
        return messages


@dataclass
class Monster(Entity):
    xp_value: int = 5
    is_boss: bool = False


@dataclass
class Item:
    x: int
    y: int
    name: str
    symbol: str
    kind: str  # "potion", "weapon", "armor"
    value: int


MONSTER_TEMPLATES = [
    # name, symbol, base_hp, base_attack, base_defense, xp_value, color
    ("rat", "r", 6, 2, 0, 3, "yellow"),
    ("goblin", "g", 10, 3, 1, 6, "green"),
    ("orc", "o", 16, 5, 2, 12, "red"),
    ("troll", "T", 28, 7, 3, 20, "magenta"),
]


def make_monster(x: int, y: int, dungeon_level: int, rng) -> Monster:
    # Harder monsters become eligible as the player descends.
    max_index = min(len(MONSTER_TEMPLATES) - 1, (dungeon_level - 1) // 2 + 1)
    name, symbol, hp, atk, df, xp, color = rng.choice(MONSTER_TEMPLATES[: max_index + 1])
    scale = 1 + (dungeon_level - 1) * 0.15
    hp = int(hp * scale)
    return Monster(
        x=x,
        y=y,
        name=name,
        symbol=symbol,
        hp=hp,
        max_hp=hp,
        attack=int(atk * scale),
        defense=df,
        color=color,
        xp_value=int(xp * scale),
    )


def make_boss(x: int, y: int) -> Monster:
    return Monster(
        x=x, y=y, name="Dungeon Lord", symbol="L",
        hp=180, max_hp=180, attack=16, defense=6,
        color="red", xp_value=0, is_boss=True,
    )


ITEM_TEMPLATES = [
    ("healing potion", "!", "potion", 15, "cyan"),
    ("short sword", "/", "weapon", 3, "white"),
    ("leather armor", "[", "armor", 2, "white"),
]


def make_item(x: int, y: int, rng) -> Item:
    name, symbol, kind, value, _color = rng.choice(ITEM_TEMPLATES)
    return Item(x=x, y=y, name=name, symbol=symbol, kind=kind, value=value)
