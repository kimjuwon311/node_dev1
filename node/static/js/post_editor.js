(function () {
  const root = document.querySelector(".post-editor");
  if (!root) return;

  const isEdit = root.getAttribute("data-is-edit") === "1";
  const postId = root.getAttribute("data-post-id") || "";

  const titleEl = document.querySelector(".post-title");
  const tagsEl = document.getElementById("tags-hidden");
  const contentEl = document.getElementById("content-input");
  const previewEl = document.getElementById("md-preview");
  const previewPane = document.getElementById("preview-pane");
  const previewTitle = document.getElementById("preview-title");
  const previewTags = document.getElementById("preview-tags");
  const autosaveStatus = document.getElementById("autosave-status");

  const btnPreview = document.getElementById("btn-preview");
  const btnDraft = document.getElementById("btn-draft");
  const btnModeRich = document.getElementById("mode-rich");
  const btnModeMd = document.getElementById("mode-md");
  const modeHelp = document.getElementById("mode-help");

  // bootstrap modals (optional)
  const linkModalEl = document.getElementById("linkModal");
  const imageModalEl = document.getElementById("imageModal");
  const bsModal = (el) => (window.bootstrap && el) ? new bootstrap.Modal(el) : null;
  const linkModal = bsModal(linkModalEl);
  const imageModal = bsModal(imageModalEl);

  const linkUrl = document.getElementById("link-url");
  const linkText = document.getElementById("link-text");
  const linkInsert = document.getElementById("link-insert");

  const imageFile = document.getElementById("image-file");
  const imageAlt = document.getElementById("image-alt");
  const imageUploadBtn = document.getElementById("image-upload");

  if (!titleEl || !contentEl || !previewEl || !previewPane) return;

  const MODE_KEY = isEdit ? `node.editor.mode.edit.${postId}` : "node.editor.mode.create";
  const DRAFT_KEY = isEdit ? `node.draft.edit.${postId}` : "node.draft.create";

  function nowLabel() {
    const d = new Date();
    return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}:${String(d.getSeconds()).padStart(2, "0")}`;
  }

  function setStatus(msg) {
    if (!autosaveStatus) return;
    autosaveStatus.textContent = msg ? `· ${msg}` : "";
  }

  function getMode() {
    return localStorage.getItem(MODE_KEY) || "rich";
  }

  function setMode(mode) {
    localStorage.setItem(MODE_KEY, mode);
    contentEl.classList.toggle("md-mode", mode === "markdown");
    btnModeRich?.classList.toggle("active", mode === "rich");
    btnModeMd?.classList.toggle("active", mode === "markdown");

    if (modeHelp) {
      modeHelp.textContent = (mode === "rich")
        ? "일반 모드: 버튼을 눌러 서식을 쉽게 넣을 수 있어요. 내부 저장은 Markdown으로 동일합니다."
        : "Markdown 모드: 마크다운을 직접 입력합니다. 미리보기에서 바로 확인할 수 있어요.";
    }
  }

  function renderPreview() {
    const t = (titleEl.value || "").trim();
    const tagsRaw = (tagsEl?.value || "").trim();
    const c = contentEl.value || "";

    previewTitle.textContent = t;
    // render tags as badges
    if (previewTags) {
      const parts = tagsRaw
        .split(",")
        .map(s => (s || "").trim())
        .filter(Boolean);
      previewTags.innerHTML = parts.map(t => `<span class="badge bg-light text-dark border me-1 mb-1">#${t}</span>`).join(" ");
    }
    previewEl.innerHTML = window.mdRender ? window.mdRender(c) : (c || "");
  }

  function togglePreview(force) {
    const open = typeof force === "boolean" ? force : !previewPane.classList.contains("show-preview");
    previewPane.classList.toggle("show-preview", open);
    root.classList.toggle("preview-open", open);
    if (open) {
      renderPreview();
      btnPreview.textContent = "편집";
    } else {
      btnPreview.textContent = "미리보기";
    }
  }

  function snapshot() {
    return {
      title: titleEl.value || "",
      tags: tagsEl?.value || "",
      content: contentEl.value || "",
      ts: Date.now()
    };
  }

  function saveDraft(manual) {
    localStorage.setItem(DRAFT_KEY, JSON.stringify(snapshot()));
    setStatus(`${manual ? "임시저장" : "자동 저장"} · ${nowLabel()}`);
  }

  function restoreDraftIfAny() {
    const raw = localStorage.getItem(DRAFT_KEY);
    if (!raw) return;

    let data = null;
    try { data = JSON.parse(raw); } catch { return; }
    if (!data) return;

    // If user already has content, do not overwrite
    const hasAny = (titleEl.value || "").trim() || (contentEl.value || "").trim() || ((tagsEl?.value || "").trim());
    if (hasAny) return;

    const ok = confirm("이전에 작성 중이던 임시저장이 있어요. 불러올까요?");
    if (!ok) return;

    titleEl.value = data.title || "";
    if (tagsEl) tagsEl.value = data.tags || "";
    contentEl.value = data.content || "";
    setStatus(`임시저장 불러옴 · ${nowLabel()}`);
  }

  // Toolbar helpers
  function wrapSelection(wrapper) {
    const start = contentEl.selectionStart;
    const end = contentEl.selectionEnd;
    const before = contentEl.value.slice(0, start);
    const sel = contentEl.value.slice(start, end);
    const after = contentEl.value.slice(end);
    const w = wrapper;
    contentEl.value = `${before}${w}${sel || "텍스트"}${w}${after}`;
    const newStart = start + w.length;
    const newEnd = newStart + (sel || "텍스트").length;
    contentEl.setSelectionRange(newStart, newEnd);
    contentEl.focus();
    renderPreview();
  }

  function insertAtLinePrefix(prefix) {
    const start = contentEl.selectionStart;
    const value = contentEl.value;
    const lineStart = value.lastIndexOf("\n", start - 1) + 1;
    contentEl.value = value.slice(0, lineStart) + prefix + value.slice(lineStart);
    const cursor = start + prefix.length;
    contentEl.setSelectionRange(cursor, cursor);
    contentEl.focus();
    renderPreview();
  }

  function insertBlock(open, close) {
    const start = contentEl.selectionStart;
    const end = contentEl.selectionEnd;
    const before = contentEl.value.slice(0, start);
    const sel = contentEl.value.slice(start, end);
    const after = contentEl.value.slice(end);
    const body = sel || "코드를 여기에 작성";
    contentEl.value = `${before}${open}${body}${close}${after}`;
    const cursor = start + open.length;
    contentEl.setSelectionRange(cursor, cursor + body.length);
    contentEl.focus();
    renderPreview();
  }

  function insertLinkModal() {
    if (!linkModal) {
      // fallback
      const url = prompt("링크 주소(URL)를 입력하세요");
      if (!url) return;
      const label = prompt("표시 텍스트(선택)") || url;
      const md = `[${label}](${url})`;
      const start = contentEl.selectionStart;
      const end = contentEl.selectionEnd;
      contentEl.setRangeText(md, start, end, "end");
      contentEl.focus();
      renderPreview();
      return;
    }

    // prefill text with selection
    const start = contentEl.selectionStart;
    const end = contentEl.selectionEnd;
    const sel = contentEl.value.slice(start, end);
    if (linkText) linkText.value = sel || "";
    if (linkUrl) linkUrl.value = "";
    linkModal.show();
  }

  function insertImageModal() {
    if (!imageModal) {
      const url = prompt("이미지 주소(URL)를 입력하세요");
      if (!url) return;
      const md = `![](${url})`;
      const start = contentEl.selectionStart;
      const end = contentEl.selectionEnd;
      contentEl.setRangeText(md, start, end, "end");
      contentEl.focus();
      renderPreview();
      return;
    }
    if (imageAlt) imageAlt.value = "";
    if (imageFile) imageFile.value = "";
    imageModal.show();
  }

  function getCsrf() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }

  async function uploadInlineImage(file) {
    const fd = new FormData();
    fd.append("file", file);

    const res = await fetch("/post/upload_image/", {
      method: "POST",
      body: fd,
      headers: {
        "X-CSRFToken": getCsrf()
      }
    });
    if (!res.ok) throw new Error("upload failed");
    const data = await res.json();
    return data.url;
  }

  function bindToolbar() {
    const toolbar = document.querySelector(".post-toolbar");
    if (!toolbar) return;
    toolbar.addEventListener("click", (e) => {
      const btn = e.target.closest("button");
      if (!btn) return;

      if (btn.dataset.wrap) {
        wrapSelection(btn.dataset.wrap);
        return;
      }
      if (btn.dataset.md) {
        insertAtLinePrefix(btn.dataset.md);
        return;
      }
      if (btn.dataset.block) {
        insertBlock(btn.dataset.block, btn.dataset.blockEnd || "");
        return;
      }
      if (btn.dataset.link) {
        insertLinkModal();
        return;
      }
      if (btn.dataset.image) {
        insertImageModal();
        return;
      }
    });
  }

  // Link modal insert
  linkInsert?.addEventListener("click", () => {
    const url = (linkUrl?.value || "").trim();
    if (!url) return;
    const text = (linkText?.value || "").trim() || url;
    const md = `[${text}](${url})`;
    const start = contentEl.selectionStart;
    const end = contentEl.selectionEnd;
    contentEl.setRangeText(md, start, end, "end");
    linkModal?.hide();
    contentEl.focus();
    renderPreview();
  });

  // Image modal upload & insert
  imageUploadBtn?.addEventListener("click", async () => {
    const file = imageFile?.files && imageFile.files[0];
    if (!file) return;

    imageUploadBtn.disabled = true;
    const oldText = imageUploadBtn.textContent;
    imageUploadBtn.textContent = "업로드 중...";

    try {
      const url = await uploadInlineImage(file);
      const alt = (imageAlt?.value || "").trim();
      const md = `![${alt}](${url})`;
      const start = contentEl.selectionStart;
      const end = contentEl.selectionEnd;
      contentEl.setRangeText(md, start, end, "end");
      imageModal?.hide();
      contentEl.focus();
      renderPreview();
    } catch (e) {
      alert("이미지 업로드에 실패했습니다.");
    } finally {
      imageUploadBtn.disabled = false;
      imageUploadBtn.textContent = oldText;
    }
  });

  // Init
  setMode(getMode());
  restoreDraftIfAny();
  bindToolbar();
  renderPreview();

  // Events
  titleEl.addEventListener("input", () => { if (root.classList.contains("preview-open")) renderPreview(); });
  // tags are managed by tags_chips.js; listen to hidden field changes
  tagsEl?.addEventListener("input", () => { if (root.classList.contains("preview-open")) renderPreview(); });
  contentEl.addEventListener("input", () => { if (root.classList.contains("preview-open")) renderPreview(); scheduleAutosave(); });

  btnPreview?.addEventListener("click", () => togglePreview());
  btnDraft?.addEventListener("click", () => saveDraft(true));
  btnModeRich?.addEventListener("click", () => setMode("rich"));
  btnModeMd?.addEventListener("click", () => setMode("markdown"));

  // Ctrl/Cmd + S => save draft
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && (e.key === "s" || e.key === "S")) {
      e.preventDefault();
      saveDraft(true);
    }
  });

  // Autosave debounce
  let autosaveTimer = null;
  function scheduleAutosave() {
    clearTimeout(autosaveTimer);
    autosaveTimer = setTimeout(() => saveDraft(false), 1500);
  }

  // When leaving, keep a draft
  window.addEventListener("beforeunload", () => {
    try { saveDraft(false); } catch {}
  });
})();
