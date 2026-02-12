(function () {
  const input = document.getElementById("tags-input");
  const box = document.getElementById("tag-suggest");
  const form = document.getElementById("post-form");
  if (!input || !box) return;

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

  function splitTags(value) {
    // allow comma / space / newline, and keep order
    const raw = (value || "")
      .replace(/\n/g, ",")
      .replace(/\s+/g, " ")
      .trim();
    if (!raw) return [];
    const parts = raw.split(",").flatMap(p => p.split(" "));
    const seen = new Set();
    const out = [];
    for (const p of parts) {
      const t = normalizeTagName(p);
      if (!t) continue;
      const k = t.toLowerCase();
      if (seen.has(k)) continue;
      seen.add(k);
      out.push(t);
    }
    return out;
  }

  function joinTags(tags) {
    return tags.map(t => `#${t}`).join(" ").trim();
  }

  function currentFragment(value) {
    // last token after comma/space/newline
    const v = (value || "").replace(/\n/g, " ");
    const parts = v.split(/[,\s]+/);
    return normalizeTagName(parts[parts.length - 1]);
  }

  function addTag(tag) {
    const tags = splitTags(input.value);
    const t = normalizeTagName(tag);
    if (t && !tags.map(x => x.toLowerCase()).includes(t.toLowerCase())) {
      tags.push(t);
    }
    input.value = joinTags(tags) + (tags.length ? " " : "");
  }

  function hide() {
    box.style.display = "none";
    box.innerHTML = "";
  }

  function show(items, modeLabel) {
    if (!items || items.length === 0) {
      hide();
      return;
    }
    box.innerHTML = "";

    if (modeLabel) {
      const label = document.createElement("div");
      label.className = "list-group-item list-group-item-secondary small";
      label.textContent = modeLabel;
      box.appendChild(label);
    }

    items.forEach(it => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "list-group-item list-group-item-action d-flex justify-content-between align-items-center";
      btn.innerHTML = `<span>#${escapeHtml(it.name)}</span><small class="text-muted">${it.count ?? 0}</small>`;
      btn.addEventListener("click", () => {
        addTag(it.name);
        input.focus();
        hide();
      });
      box.appendChild(btn);
    });

    box.style.display = "block";
  }

  async function fetchSuggest(q) {
    const url = new URL("/api/tags/suggest", window.location.origin);
    if (q) url.searchParams.set("q", q);
    url.searchParams.set("limit", "10");

    const res = await fetch(url.toString(), { headers: { "Accept": "application/json" } });
    if (!res.ok) return [];
    const data = await res.json();
    return data.items || [];
  }

  async function updateSuggest() {
    const frag = currentFragment(input.value);
    const q = frag;
    if (q === lastQuery) return;
    lastQuery = q;

    const items = await fetchSuggest(q);
    show(items, q ? "추천 키워드" : "인기 키워드");
  }

  function scheduleUpdate() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(updateSuggest, 120);
  }

  input.addEventListener("input", scheduleUpdate);
  input.addEventListener("focus", () => {
    lastQuery = null;
    scheduleUpdate();
  });

  document.addEventListener("click", (e) => {
    if (e.target === input || box.contains(e.target)) return;
    hide();
  });

  // Enter: confirm current fragment as a tag
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const frag = currentFragment(input.value);
      if (frag) addTag(frag);
      hide();
    }
  });

  // Before submit: normalize to comma-separated (backend expects commas)
  if (form) {
    form.addEventListener("submit", () => {
      const tags = splitTags(input.value);
      input.value = tags.join(", ");
    });
  }
})();
