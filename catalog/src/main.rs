use axum::{
    Router,
    extract::{Path, State},
    http::StatusCode,
    response::{IntoResponse, Json},
    routing::{delete, get, post},
};
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use std::sync::{Arc, Mutex};
use tower_http::services::ServeDir;

struct AppState {
    db: Mutex<Connection>,
}

#[derive(Serialize)]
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

async fn list_entries(State(state): State<Arc<AppState>>) -> impl IntoResponse {
    let db = state.db.lock().unwrap();
    let mut stmt = db
        .prepare("SELECT id, title, url, note, tag, added_at, read FROM entries ORDER BY added_at DESC")
        .unwrap();
    let entries: Vec<Entry> = stmt
        .query_map([], |row| {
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
        .collect();
    Json(entries)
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
