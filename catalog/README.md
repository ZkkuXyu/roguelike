# catalog

A small reading-list web app: Axum + SQLite on the backend, a static HTML/JS
frontend served from the same process.

## Running

```
cargo run
```

Listens on `http://127.0.0.1:4780` and creates `catalog.db` next to the
binary on first run (gitignored — it's local state, not source).

## API

- `GET /api/entries` — list all entries, newest first.
- `POST /api/entries` — add one: `{ "title", "url", "note", "tag" }`.
- `POST /api/entries/:id/toggle` — flip an entry's read status.
- `DELETE /api/entries/:id` — remove an entry.
- `POST /api/entries/filter` — smart filter, see below.

## Smart filters

Beyond the basic CRUD, `/api/entries/filter` runs a small
[pebble](../pebble) script against every entry and keeps the ones it
accepts — a way to express ad-hoc views ("unread rust links", "anything
tagged 'later'") without a query language. pebble is embedded directly as
a Rust dependency (`pebble = { path = "../pebble" }` in `Cargo.toml`), via
its `Script::load`/`call` embedding API.

The script must define a top-level `matches` function:

```
let matches = fn(title, url, note, tag, read) {
    return tag == "rust" and !read
}
```

```
curl -X POST localhost:4780/api/entries/filter \
  -H "Content-Type: application/json" \
  -d '{"script": "let matches = fn(title, url, note, tag, read) { return tag == \"rust\" and !read }"}'
```

A script with a syntax/runtime error, or one missing `matches` entirely,
gets a `400` with `{"error": "..."}` rather than crashing the server —
`apply_filter` in `src/main.rs` is the testable core of this (see
`#[cfg(test)] mod tests` at the bottom of the file).

## Tests

```
cargo test
```
