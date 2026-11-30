"""Curses-based terminal rendering and input loop for the roguelike."""
import curses

from . import mapgen
from .game import Game

KEYS_TO_DIRECTION = {
    curses.KEY_UP: "up", ord("k"): "up", ord("w"): "up",
    curses.KEY_DOWN: "down", ord("j"): "down", ord("s"): "down",
    curses.KEY_LEFT: "left", ord("h"): "left", ord("a"): "left",
    curses.KEY_RIGHT: "right", ord("l"): "right", ord("d"): "right",
}

COLOR_MAP = {
    "white": curses.COLOR_WHITE,
    "yellow": curses.COLOR_YELLOW,
    "green": curses.COLOR_GREEN,
    "red": curses.COLOR_RED,
    "magenta": curses.COLOR_MAGENTA,
    "cyan": curses.COLOR_CYAN,
}

STATUS_HEIGHT = 4
LOG_HEIGHT = 4


def _init_colors():
    pairs = {}
    try:
        curses.start_color()
        curses.use_default_colors()
        for i, (name, color) in enumerate(COLOR_MAP.items(), start=1):
            curses.init_pair(i, color, -1)
            pairs[name] = curses.color_pair(i)
    except curses.error:
        pass  # terminal doesn't support color; render_map falls back to no color
    return pairs


def _draw_map(stdscr, game: Game, color_pairs, max_y, max_x):
    visible = game.visible_tiles()
    player = game.player

    view_h = max_y - STATUS_HEIGHT - LOG_HEIGHT
    view_w = max_x
    cam_x = max(0, min(player.x - view_w // 2, len(game.grid[0]) - view_w))
    cam_y = max(0, min(player.y - view_h // 2, len(game.grid) - view_h))

    for row in range(view_h):
        gy = cam_y + row
        if gy < 0 or gy >= len(game.grid):
            continue
        for col in range(view_w):
            gx = cam_x + col
            if gx < 0 or gx >= len(game.grid[0]):
                continue
            if (gx, gy) in visible:
                ch = game.grid[gy][gx]
                attr = curses.A_BOLD if ch == mapgen.STAIRS_DOWN else curses.A_NORMAL
                try:
                    stdscr.addch(row, col, ch, attr)
                except curses.error:
                    pass
            elif (gx, gy) in game.explored:
                ch = game.grid[gy][gx]
                try:
                    stdscr.addch(row, col, ch, curses.A_DIM)
                except curses.error:
                    pass

    for item in game.items:
        if (item.x, item.y) in visible:
            sy, sx = item.y - cam_y, item.x - cam_x
            if 0 <= sy < view_h and 0 <= sx < view_w:
                try:
                    stdscr.addch(sy, sx, item.symbol, curses.A_BOLD)
                except curses.error:
                    pass

    for monster in game.monsters:
        if monster.alive and (monster.x, monster.y) in visible:
            sy, sx = monster.y - cam_y, monster.x - cam_x
            if 0 <= sy < view_h and 0 <= sx < view_w:
                attr = color_pairs.get(monster.color, 0) | curses.A_BOLD
                try:
                    stdscr.addch(sy, sx, monster.symbol, attr)
                except curses.error:
                    pass

    py, px = player.y - cam_y, player.x - cam_x
    if 0 <= py < view_h and 0 <= px < view_w:
        try:
            stdscr.addch(py, px, player.symbol, curses.A_BOLD)
        except curses.error:
            pass

    return view_h


def _draw_status(stdscr, game: Game, view_h, max_x):
    player = game.player
    bar_len = 20
    filled = int(bar_len * player.hp / player.max_hp) if player.max_hp else 0
    hp_bar = "[" + "#" * filled + "-" * (bar_len - filled) + "]"
    line1 = f"HP {player.hp}/{player.max_hp} {hp_bar}  LVL {player.level} XP {player.xp}/{player.xp_to_next}"
    line2 = f"ATK {player.attack} DEF {player.defense}  Dungeon Lv.{game.dungeon_level}  Turn {game.turn}"
    line3 = "Move: arrows/hjkl/wasd  i: inventory  q: quit"
    try:
        stdscr.addstr(view_h, 0, line1[: max_x - 1])
        stdscr.addstr(view_h + 1, 0, line2[: max_x - 1])
        stdscr.addstr(view_h + 2, 0, line3[: max_x - 1])
    except curses.error:
        pass


def _draw_log(stdscr, game: Game, view_h, max_x):
    start_row = view_h + STATUS_HEIGHT - 1
    recent = game.messages[-LOG_HEIGHT:]
    for i, message in enumerate(recent):
        try:
            stdscr.addstr(start_row + i, 0, message[: max_x - 1])
        except curses.error:
            pass


def _draw_inventory(stdscr, game: Game, max_y, max_x):
    page = 0
    while True:
        max_y, max_x = stdscr.getmaxyx()
        per_page = max(1, min(9, max_y - 3))
        total_pages = max(1, -(-len(game.player.inventory) // per_page))
        page = max(0, min(page, total_pages - 1))
        start = page * per_page
        page_items = game.player.inventory[start:start + per_page]

        stdscr.erase()
        try:
            header = "Inventory - number to use, any other key to close"
            if total_pages > 1:
                header += f"  (page {page + 1}/{total_pages}, n/p to flip)"
            stdscr.addstr(0, 0, header[: max_x - 1])
            if not game.player.inventory:
                stdscr.addstr(2, 0, "  (empty)")
            for i, item in enumerate(page_items):
                stdscr.addstr(2 + i, 0, f"  {i + 1}. {item.name} ({item.kind})"[: max_x - 1])
        except curses.error:
            pass
        stdscr.refresh()

        key = stdscr.getch()
        if key in (ord("n"), ord("N")) and page < total_pages - 1:
            page += 1
            continue
        if key in (ord("p"), ord("P")) and page > 0:
            page -= 1
            continue
        if ord("1") <= key <= ord("9"):
            local_index = key - ord("1")
            if local_index < len(page_items):
                game.use_item(start + local_index)
        return


def _draw_game_over(stdscr, game: Game):
    stdscr.erase()
    try:
        stdscr.addstr(0, 0, "You died."[: stdscr.getmaxyx()[1] - 1])
        stdscr.addstr(1, 0, f"Reached dungeon level {game.dungeon_level}, turn {game.turn}."[: stdscr.getmaxyx()[1] - 1])
        stdscr.addstr(3, 0, "Press any key to exit."[: stdscr.getmaxyx()[1] - 1])
    except curses.error:
        pass
    stdscr.refresh()
    stdscr.getch()


def _draw_win_screen(stdscr, game: Game):
    stdscr.erase()
    try:
        stdscr.addstr(0, 0, "You defeated the Dungeon Lord. You win!"[: stdscr.getmaxyx()[1] - 1])
        stdscr.addstr(1, 0, f"Final level: {game.dungeon_level}, turn {game.turn}, "
                             f"character level {game.player.level}."[: stdscr.getmaxyx()[1] - 1])
        stdscr.addstr(3, 0, "Press any key to exit."[: stdscr.getmaxyx()[1] - 1])
    except curses.error:
        pass
    stdscr.refresh()
    stdscr.getch()


def run(stdscr, seed=None):
    try:
        curses.curs_set(0)
    except curses.error:
        pass  # terminal doesn't support cursor visibility control
    stdscr.nodelay(False)
    color_pairs = _init_colors()
    game = Game(seed=seed)
    game.log("You descend into the dungeon.")

    while True:
        stdscr.erase()
        max_y, max_x = stdscr.getmaxyx()
        view_h = _draw_map(stdscr, game, color_pairs, max_y, max_x)
        _draw_status(stdscr, game, view_h, max_x)
        _draw_log(stdscr, game, view_h, max_x)
        stdscr.refresh()

        if game.game_over:
            _draw_game_over(stdscr, game)
            return
        if game.won:
            _draw_win_screen(stdscr, game)
            return

        key = stdscr.getch()
        if key in (ord("q"), ord("Q")):
            return
        elif key == ord("i"):
            _draw_inventory(stdscr, game, max_y, max_x)
        elif key in KEYS_TO_DIRECTION:
            game.move_player(KEYS_TO_DIRECTION[key])


def main(stdscr, seed=None):
    run(stdscr, seed=seed)
