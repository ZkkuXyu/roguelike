const indexEl = document.getElementById("index");
const countEl = document.getElementById("count");
const nextNumberEl = document.getElementById("next-number");
const form = document.getElementById("add-form");

async function loadEntries() {
  const res = await fetch("/api/entries");
  const entries = await res.json();
  render(entries);
}

function render(entries) {
  indexEl.innerHTML = "";

  if (entries.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-note";
    empty.textContent = "the drawer is empty";
    indexEl.appendChild(empty);
  }

  for (const entry of entries) {
    indexEl.appendChild(buildEntry(entry));
  }

  countEl.textContent = `${entries.length} entr${entries.length === 1 ? "y" : "ies"}`;
  nextNumberEl.textContent = `No. ${entries.length + 1}`;
}

function buildEntry(entry) {
  const row = document.createElement("div");
  row.className = "entry" + (entry.read ? " is-read" : "");

  const title = document.createElement("div");
  title.className = "entry-title";
  const link = document.createElement("a");
  link.href = entry.url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = entry.title;
  title.appendChild(link);
  row.appendChild(title);

  const meta = document.createElement("div");
  meta.className = "entry-meta";
  meta.textContent = entry.added_at;
  row.appendChild(meta);

  if (entry.note) {
    const note = document.createElement("div");
    note.className = "entry-note";
    note.textContent = entry.note;
    row.appendChild(note);
  }

  if (entry.tag) {
    const tag = document.createElement("div");
    tag.className = "entry-tag";
    tag.textContent = entry.tag;
    tag.style.gridColumn = "1 / -1";
    row.appendChild(tag);
  }

  const actions = document.createElement("div");
  actions.className = "entry-actions";

  const toggleBtn = document.createElement("button");
  toggleBtn.textContent = entry.read ? "mark unread" : "mark read";
  toggleBtn.addEventListener("click", async () => {
    await fetch(`/api/entries/${entry.id}/toggle`, { method: "POST" });
    loadEntries();
  });
  actions.appendChild(toggleBtn);

  const deleteBtn = document.createElement("button");
  deleteBtn.textContent = "withdraw";
  deleteBtn.addEventListener("click", async () => {
    await fetch(`/api/entries/${entry.id}`, { method: "DELETE" });
    loadEntries();
  });
  actions.appendChild(deleteBtn);

  row.appendChild(actions);

  return row;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const data = new FormData(form);
  const payload = {
    title: data.get("title"),
    url: data.get("url"),
    note: data.get("note") || "",
    tag: data.get("tag") || "",
  };
  await fetch("/api/entries", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  form.reset();
  loadEntries();
});

loadEntries();
