(function () {
  const hidden = document.getElementById("tags-hidden");
  const chipWrap = document.getElementById("tags-chips");
  const input = document.getElementById("tags-chip-input");
  const suggestBox = document.getElementById("tag-suggest");
  const form = document.getElementById("post-form");

  if (!hidden || !chipWrap || !input) return;

  let tags = [];
  let debounceTimer = null;
  let lastQuery = null;

  function escapeHtml(s) {
    return String(s)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function normalizeTagName(name) {
    return (name || "")
      .replace(/^#+/, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function syncHidden() {
    hidden.value = tags.join(", ");
  }

  function renderChips() {
    chipWrap.innerHTML = "";
    tags.forEach((t) => {
      const span = document.createElement("span");
      span.className = "tag-chip";
      span.innerHTML = `<span>#${escapeHtml(t)}</span>`;

      const btn = document.createElement("button");
      btn.type = "button";
      btn.setAttribute("aria-label", "remove");
      btn.innerHTML = "×";
      btn.addEventListener("click", () => {
        removeTag(t);
        input.focus();
      });

      span.appendChild(btn);
      chipWrap.appendChild(span);
    });
  }

  function addTag(raw) {
    const t = normalizeTagName(raw);
    if (!t) return;
    const key = t.toLowerCase();
    if (tags.map((x) => x.toLowerCase()).includes(key)) return;
    tags.push(t);
    syncHidden();
    renderChips();
  }

  function removeTag(raw) {
    const t = normalizeTagName(raw);
    const key = t.toLowerCase();
    tags = tags.filter((x) => x.toLowerCase() !== key);
    syncHidden();
    renderChips();
  }

  function parseInitial() {
    const raw = (hidden.value || "").trim();
    if (!raw) return;

    const parts = raw
      .replace(/\n/g, ",")
      .split(",")
      .flatMap((p) => p.split(/\s+/g))
      .map(normalizeTagName)
      .filter(Boolean);

    const seen = new Set();
    tags = [];
    for (const p of parts) {
      const k = p.toLowerCase();
      if (seen.has(k)) continue;
      seen.add(k);
      tags.push(p);
    }

    syncHidden();
    renderChips();
  }

  function hideSuggest() {
    if (!suggestBox) return;
    suggestBox.style.display = "none";
    suggestBox.innerHTML = "";
  }

  function showSuggest(items, modeLabel) {
    if (!suggestBox) return;
    if (!items || items.length === 0) {
      hideSuggest();
      return;
    }

    suggestBox.innerHTML = "";

    if (modeLabel) {
      const label = document.createElement("div");
      label.className = "list-group-item list-group-item-secondary small";
      label.textContent = modeLabel;
      suggestBox.appendChild(label);
    }

    items.forEach((it) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        "list-group-item list-group-item-action d-flex justify-content-between align-items-center";
      btn.innerHTML = `<span>#${escapeHtml(it.name)}</span><small class="text-muted">${it.count ?? 0}</small>`;
      btn.addEventListener("click", () => {
        addTag(it.name);
        input.value = "";
        input.focus();
        hideSuggest();
      });
      suggestBox.appendChild(btn);
    });

    suggestBox.style.display = "block";
  }

  async function fetchSuggest(q) {
    const url = new URL("/api/tags/suggest", window.location.origin);
    if (q) url.searchParams.set("q", q);
    url.searchParams.set("limit", "10");

    const res = await fetch(url.toString(), {
      headers: { Accept: "application/json" },
    });
    if (!res.ok) return [];
    const data = await res.json();
    return data.items || [];
  }

  async function updateSuggest() {
    const frag = normalizeTagName(input.value);
    const q = frag;
    if (q === lastQuery) return;
    lastQuery = q;

    const items = await fetchSuggest(q);
    showSuggest(items, q ? "추천 키워드" : "인기 키워드");
  }

  function scheduleSuggest() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(updateSuggest, 120);
  }

  input.addEventListener("input", scheduleSuggest);
  input.addEventListener("focus", () => {
    lastQuery = null;
    scheduleSuggest();
  });

  document.addEventListener("click", (e) => {
    if (!suggestBox) return;
    if (e.target === input || suggestBox.contains(e.target)) return;
    hideSuggest();
  });

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const v = normalizeTagName(input.value);
      if (v) addTag(v);
      input.value = "";
      hideSuggest();
    } else if (e.key === "Backspace") {
      if (input.value === "" && tags.length > 0) {
        removeTag(tags[tags.length - 1]);
      }
    }
  });

  if (form) {
    form.addEventListener("submit", () => {
      syncHidden();
    });
  }

  parseInitial();
})();
