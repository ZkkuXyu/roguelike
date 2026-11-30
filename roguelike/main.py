#!/usr/bin/env python3
"""Entry point for the terminal roguelike."""
import argparse
import curses
import sys

from roguelike.render_curses import main


def cli():
    parser = argparse.ArgumentParser(description="A tiny terminal roguelike.")
    parser.add_argument("--seed", type=int, default=None, help="Dungeon RNG seed.")
    args = parser.parse_args()

    if not sys.stdout.isatty():
        print("This game needs an interactive terminal to run.", file=sys.stderr)
        sys.exit(1)

    try:
        curses.wrapper(main, args.seed)
    except KeyboardInterrupt:
        print("Quit.")


if __name__ == "__main__":
    cli()
