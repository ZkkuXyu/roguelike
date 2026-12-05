const indexEl = document.getElementById("index");
const countEl = document.getElementById("count");
const nextNumberEl = document.getElementById("next-number");
const form = document.getElementById("add-form");
const filterScriptEl = document.getElementById("filter-script");
const filterErrorEl = document.getElementById("filter-error");
const applyFilterBtn = document.getElementById("apply-filter");
const filterPresetsEl = document.getElementById("filter-presets");

const PRESET_SCRIPTS = {
  unread: 'let matches = fn(title, url, note, tag, read) { return !read }',
  read: 'let matches = fn(title, url, note, tag, read) { return read }',
};

// null when no filter is applied (showing everything).
let activeFilterScript = null;

async function loadEntries() {
  const res = await fetch("/api/entries");
  const entries = await res.json();
  return entries;
}

async function applyFilter(script) {
  const res = await fetch("/api/entries/filter", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ script }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ error: `HTTP ${res.status}` }));
    throw new Error(body.error || `HTTP ${res.status}`);
  }
  return res.json();
}

// Reloads and renders whatever should currently be on screen: the active
// filter's results if one is set, otherwise everything. Called after every
// mutation (add/toggle/delete) so the view stays consistent with the
// current filter instead of silently reverting to "show all".
async function refresh() {
  if (activeFilterScript === null) {
    showFilterError(null);
    render(await loadEntries(), null);
    return;
  }
  try {
    const matched = await applyFilter(activeFilterScript);
    showFilterError(null);
    const total = (await loadEntries()).length;
    render(matched, total);
  } catch (err) {
    showFilterError(err.message);
  }
}

function showFilterError(message) {
  if (message) {
    filterErrorEl.textContent = message;
    filterErrorEl.hidden = false;
  } else {
    filterErrorEl.hidden = true;
  }
}

function render(entries, totalWhenFiltered) {
  indexEl.innerHTML = "";

  if (entries.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-note";
    empty.textContent = totalWhenFiltered === null ? "the drawer is empty" : "nothing matches this filter";
    indexEl.appendChild(empty);
  }

  for (const entry of entries) {
    indexEl.appendChild(buildEntry(entry));
  }

  countEl.textContent = totalWhenFiltered === null
    ? `${entries.length} entr${entries.length === 1 ? "y" : "ies"}`
    : `${entries.length} of ${totalWhenFiltered} match`;
  nextNumberEl.textContent = `No. ${(totalWhenFiltered ?? entries.length) + 1}`;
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
    refresh();
  });
  actions.appendChild(toggleBtn);

  const deleteBtn = document.createElement("button");
  deleteBtn.textContent = "withdraw";
  deleteBtn.addEventListener("click", async () => {
    await fetch(`/api/entries/${entry.id}`, { method: "DELETE" });
    refresh();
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
  refresh();
});

filterPresetsEl.addEventListener("click", (e) => {
  const preset = e.target.dataset.preset;
  if (!preset) return;
  if (preset === "all") {
    activeFilterScript = null;
    filterScriptEl.value = "";
  } else {
    activeFilterScript = PRESET_SCRIPTS[preset];
    filterScriptEl.value = activeFilterScript;
  }
  refresh();
});

applyFilterBtn.addEventListener("click", () => {
  const script = filterScriptEl.value.trim();
  activeFilterScript = script === "" ? null : script;
  refresh();
});

refresh();
