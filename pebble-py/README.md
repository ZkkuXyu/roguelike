# pebble-py

Python bindings for [pebble](../pebble)'s embedding API (`pebble::Script`),
built with [PyO3](https://pyo3.rs). Lets Python code load a pebble script
once and call its functions repeatedly with ordinary Python values.

Built for [`roguelike`](../roguelike)'s scripted monster AI, but generic —
nothing here is specific to that game.

## Building

```
python3 -m venv .venv          # or point at an existing one, e.g. roguelike/.venv
source .venv/bin/activate
pip install maturin
maturin develop --release
```

`maturin develop` compiles the Rust extension and installs it into whichever
virtualenv is active, so `import pebble_py` works from Python in that venv.

## Usage

```python
from pebble_py import Script

script = Script("""
    let decide = fn(dist) {
        if (dist < 2) { return "attack" }
        return "advance"
    }
""")

print(script.call("decide", 1))   # "attack"
print(script.call("decide", 5))   # "advance"
```

- `Script(source)` parses and runs `source`, raising `ValueError` on a
  lex/parse/runtime error.
- `.call(name, *args)` calls the top-level function `name` with `args`
  (each one of `None`, `bool`, `int`/`float`, or `str`) and returns the
  result converted back to Python. Raises `ValueError` if the function
  doesn't exist, the arity is wrong, or the script errors at runtime.
- A script's state (anything in a closure, e.g. a counter) persists across
  calls on the same `Script` instance, since it's the same interpreter
  underneath — it's only reset by creating a new `Script`.

Values pebble can't represent in Python (functions, pebble-internal VM
values) raise `ValueError` if returned from a script.
