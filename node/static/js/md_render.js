/*
  Tiny & safe-ish markdown renderer for preview (no external deps).
  Supports: headings, bold/italic, inline code, code blocks, blockquote,
  links, images, lists, line breaks.

  NOTE: This intentionally escapes HTML to avoid XSS.
*/

function mdEscapeHtml(s) {
  return String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function mdRender(src) {
  const text = (src || "").replace(/\r\n/g, "\n");
  const lines = text.split("\n");

  let html = "";
  let inCode = false;
  let codeBuf = [];
  let inList = false;

  function flushList() {
    if (inList) {
      html += "</ul>";
      inList = false;
    }
  }

  function inline(s) {
    // escape first
    let out = mdEscapeHtml(s);

    // images: ![alt](url)
    out = out.replace(/!\[([^\]]*)\]\(([^\)]+)\)/g, (m, alt, url) => {
      const safeAlt = mdEscapeHtml(alt);
      const safeUrl = mdEscapeHtml(url);
      return `<img src="${safeUrl}" alt="${safeAlt}" class="md-img"/>`;
    });

    // links: [text](url)
    out = out.replace(/\[([^\]]+)\]\(([^\)]+)\)/g, (m, label, url) => {
      const safeLabel = mdEscapeHtml(label);
      const safeUrl = mdEscapeHtml(url);
      return `<a href="${safeUrl}" target="_blank" rel="noopener noreferrer">${safeLabel}</a>`;
    });

    // inline code: `code`
    out = out.replace(/`([^`]+)`/g, (m, c) => `<code>${mdEscapeHtml(c)}</code>`);

    // bold: **text**
    out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");

    // italic: *text*
    out = out.replace(/\*([^*]+)\*/g, "<em>$1</em>");

    return out;
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    // code fences
    if (line.trim().startsWith("```")) {
      if (!inCode) {
        flushList();
        inCode = true;
        codeBuf = [];
      } else {
        inCode = false;
        const code = mdEscapeHtml(codeBuf.join("\n"));
        html += `<pre><code>${code}</code></pre>`;
      }
      continue;
    }

    if (inCode) {
      codeBuf.push(line);
      continue;
    }

    const t = line.trim();
    if (!t) {
      flushList();
      html += "<br/>";
      continue;
    }

    // headings
    if (t.startsWith("#### ")) {
      flushList();
      html += `<h4>${inline(t.slice(5))}</h4>`;
      continue;
    }
    if (t.startsWith("### ")) {
      flushList();
      html += `<h3>${inline(t.slice(4))}</h3>`;
      continue;
    }
    if (t.startsWith("## ")) {
      flushList();
      html += `<h2>${inline(t.slice(3))}</h2>`;
      continue;
    }
    if (t.startsWith("# ")) {
      flushList();
      html += `<h1>${inline(t.slice(2))}</h1>`;
      continue;
    }

    // blockquote
    if (t.startsWith("> ")) {
      flushList();
      html += `<blockquote>${inline(t.slice(2))}</blockquote>`;
      continue;
    }

    // unordered list
    if (t.startsWith("- ") || t.startsWith("* ")) {
      if (!inList) {
        flushList();
        html += "<ul>";
        inList = true;
      }
      html += `<li>${inline(t.slice(2))}</li>`;
      continue;
    }

    flushList();
    html += `<p>${inline(t)}</p>`;
  }

  flushList();
  if (inCode) {
    const code = mdEscapeHtml(codeBuf.join("\n"));
    html += `<pre><code>${code}</code></pre>`;
  }
  return html;
}

window.mdRender = mdRender;
