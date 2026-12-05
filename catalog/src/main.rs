use axum::{
    Router,
    extract::{Path, State},
    http::StatusCode,
    response::{IntoResponse, Json},
    routing::{delete, get, post},
};
use pebble::value::Value;
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use std::rc::Rc;
use std::sync::{Arc, Mutex};
use tower_http::services::ServeDir;

struct AppState {
    db: Mutex<Connection>,
}

#[derive(Debug, Serialize)]
struct Entry {
    id: i64,
    title: String,
    url: String,
    note: String,
    tag: String,
    added_at: String,
    read: bool,
}

#[derive(Deserialize)]
struct NewEntry {
    title: String,
    url: String,
    note: String,
    tag: String,
}

#[derive(Deserialize)]
struct FilterRequest {
    /// A pebble script defining `matches(title, url, note, tag, read)`,
    /// run against every entry; entries where it returns truthy are kept.
    script: String,
}

#[tokio::main]
async fn main() {
    let conn = Connection::open("catalog.db").expect("open db");
    conn.execute(
        "CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            tag TEXT NOT NULL DEFAULT '',
            added_at TEXT NOT NULL,
            read INTEGER NOT NULL DEFAULT 0
        )",
        [],
    )
    .expect("create table");

    let state = Arc::new(AppState {
        db: Mutex::new(conn),
    });

    let app = Router::new()
        .route("/api/entries", get(list_entries).post(add_entry))
        .route("/api/entries/filter", post(filter_entries))
        .route("/api/entries/:id/toggle", post(toggle_entry))
        .route("/api/entries/:id", delete(delete_entry))
        .nest_service("/", ServeDir::new("static"))
        .with_state(state);

    let listener = tokio::net::TcpListener::bind("127.0.0.1:4780")
        .await
        .expect("bind");
    println!("catalog listening on http://127.0.0.1:4780");
    axum::serve(listener, app).await.expect("serve");
}

fn fetch_all_entries(db: &Connection) -> Vec<Entry> {
    let mut stmt = db
        .prepare("SELECT id, title, url, note, tag, added_at, read FROM entries ORDER BY added_at DESC")
        .unwrap();
    stmt.query_map([], |row| {
        Ok(Entry {
            id: row.get(0)?,
            title: row.get(1)?,
            url: row.get(2)?,
            note: row.get(3)?,
            tag: row.get(4)?,
            added_at: row.get(5)?,
            read: row.get::<_, i64>(6)? != 0,
        })
    })
    .unwrap()
    .filter_map(|r| r.ok())
    .collect()
}

async fn list_entries(State(state): State<Arc<AppState>>) -> impl IntoResponse {
    let db = state.db.lock().unwrap();
    Json(fetch_all_entries(&db))
}

/// Runs `script_source`'s `matches` function against every entry, keeping
/// the ones it returns truthy for. The script sees each entry's title,
/// url, note, tag, and read status as plain pebble values; it has no
/// access to anything else (no I/O, no other entries).
fn apply_filter(script_source: &str, entries: Vec<Entry>) -> Result<Vec<Entry>, String> {
    let mut script = pebble::Script::load(script_source)?;
    let mut matched = Vec::with_capacity(entries.len());
    for entry in entries {
        let args = vec![
            Value::Str(Rc::new(entry.title.clone())),
            Value::Str(Rc::new(entry.url.clone())),
            Value::Str(Rc::new(entry.note.clone())),
            Value::Str(Rc::new(entry.tag.clone())),
            Value::Bool(entry.read),
        ];
        if script.call("matches", args)?.truthy() {
            matched.push(entry);
        }
    }
    Ok(matched)
}

async fn filter_entries(
    State(state): State<Arc<AppState>>,
    Json(req): Json<FilterRequest>,
) -> impl IntoResponse {
    let entries = {
        let db = state.db.lock().unwrap();
        fetch_all_entries(&db)
    };
    match apply_filter(&req.script, entries) {
        Ok(matched) => Json(matched).into_response(),
        Err(err) => (StatusCode::BAD_REQUEST, Json(serde_json::json!({ "error": err }))).into_response(),
    }
}

async fn add_entry(
    State(state): State<Arc<AppState>>,
    Json(new_entry): Json<NewEntry>,
) -> impl IntoResponse {
    let db = state.db.lock().unwrap();
    let added_at = chrono::Local::now().format("%Y-%m-%d").to_string();
    db.execute(
        "INSERT INTO entries (title, url, note, tag, added_at, read) VALUES (?1, ?2, ?3, ?4, ?5, 0)",
        rusqlite::params![new_entry.title, new_entry.url, new_entry.note, new_entry.tag, added_at],
    )
    .unwrap();
    StatusCode::CREATED
}

async fn toggle_entry(State(state): State<Arc<AppState>>, Path(id): Path<i64>) -> impl IntoResponse {
    let db = state.db.lock().unwrap();
    db.execute(
        "UPDATE entries SET read = 1 - read WHERE id = ?1",
        rusqlite::params![id],
    )
    .unwrap();
    StatusCode::OK
}

async fn delete_entry(State(state): State<Arc<AppState>>, Path(id): Path<i64>) -> impl IntoResponse {
    let db = state.db.lock().unwrap();
    db.execute("DELETE FROM entries WHERE id = ?1", rusqlite::params![id])
        .unwrap();
    StatusCode::OK
}

#[cfg(test)]
mod tests {
    use super::*;

    fn entry(id: i64, title: &str, tag: &str, read: bool) -> Entry {
        Entry {
            id,
            title: title.to_string(),
            url: "https://example.com".to_string(),
            note: String::new(),
            tag: tag.to_string(),
            added_at: "2026-01-01".to_string(),
            read,
        }
    }

    #[test]
    fn filters_by_tag() {
        let entries = vec![
            entry(1, "a", "rust", false),
            entry(2, "b", "python", false),
            entry(3, "c", "rust", true),
        ];
        let matched = apply_filter(
            "let matches = fn(title, url, note, tag, read) { return tag == \"rust\" }",
            entries,
        )
        .unwrap();
        assert_eq!(matched.len(), 2);
        assert_eq!(matched[0].id, 1);
        assert_eq!(matched[1].id, 3);
    }

    #[test]
    fn filters_unread_only() {
        let entries = vec![
            entry(1, "a", "rust", false),
            entry(2, "b", "rust", true),
        ];
        let matched = apply_filter(
            "let matches = fn(title, url, note, tag, read) { return !read }",
            entries,
        )
        .unwrap();
        assert_eq!(matched.len(), 1);
        assert_eq!(matched[0].id, 1);
    }

    #[test]
    fn empty_entries_short_circuits_without_calling_the_script() {
        let matched = apply_filter("let matches = fn(title, url, note, tag, read) { return true }", vec![]).unwrap();
        assert!(matched.is_empty());
    }

    #[test]
    fn syntax_error_in_script_is_a_clean_error_not_a_panic() {
        let err = apply_filter("let matches = fn( {", vec![entry(1, "a", "rust", false)]).unwrap_err();
        assert!(!err.is_empty());
    }

    #[test]
    fn missing_matches_function_is_a_clean_error() {
        let err = apply_filter("let x = 1", vec![entry(1, "a", "rust", false)]).unwrap_err();
        assert!(err.contains("matches"));
    }
}
