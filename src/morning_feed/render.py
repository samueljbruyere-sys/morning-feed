"""Render a digest as a static, offline HTML page using OpenUI's browser bundle.

One file per day, no server, no CDN, no API key. The OpenUI bundle is vendored
locally by `scripts/setup-viewer.sh`, so opening the page makes no third-party
requests at all — which matters more for a companion people are meant to trust
than it does for a demo.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .openui import digest_to_openui, program_stats

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<link rel="stylesheet" href="vendor/openui-styles.css">
<style>
  /* The surface comes from OpenUI's own token, so the page follows whatever
     theme the components render (light or dark) instead of fighting it. */
  html, body {
    margin: 0;
    background: var(--openui-background, #0f1115);
    font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  }
  .wrap { max-width: 780px; margin: 0 auto; padding: 20px 14px 72px; }
  #toast {
    position: fixed; left: 50%; bottom: 20px; transform: translateX(-50%);
    background: #1f2933; color: #fff; padding: 10px 14px; border-radius: 8px;
    font-size: 14px; max-width: 90vw; box-shadow: 0 6px 24px rgba(0, 0, 0, .25);
  }
  .missing {
    background: #fff3cd; border: 1px solid #ffecb5; padding: 12px 14px;
    border-radius: 8px; font-size: 14px;
  }
</style>
</head>
<body>
<div class="wrap"><div id="root"></div></div>
<div id="toast" hidden></div>
<script id="program" type="application/json">__PROGRAM_JSON__</script>
<script src="vendor/openui-bundle.min.js"></script>
<script>
(function () {
  var root = document.getElementById("root");
  if (!window.__OpenUI) {
    root.innerHTML = '<div class="missing">OpenUI bundle not found. Run ' +
      '<code>scripts/setup-viewer.sh</code> to install and vendor it.</div>';
    return;
  }

  var program = JSON.parse(document.getElementById("program").textContent);
  var ui = window.__OpenUI;
  var toastTimer = null;

  function toast(message) {
    var el = document.getElementById("toast");
    el.textContent = message;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, 2600);
  }

  function record(event) {
    try {
      var log = JSON.parse(localStorage.getItem("morning-feed-feedback") || "[]");
      log.push({ at: new Date().toISOString(), event: event });
      localStorage.setItem("morning-feed-feedback", JSON.stringify(log));
    } catch (err) {
      /* private mode or quota: feedback is best-effort by design */
    }
  }

  function onAction(event) {
    // @OpenUrl does not open anything by itself; the host has to do it.
    if (event && event.type === "open_url" && event.params && event.params.url) {
      window.open(event.params.url, "_blank", "noopener");
      return;
    }
    record(event);
    var message = (event && (event.humanFriendlyMessage ||
      (event.params && event.params.message))) || "feedback recorded";
    toast(message);
  }

  ui.createRoot(root).render(
    ui.React.createElement(ui.Renderer, {
      response: program,
      library: ui.openuiChatLibrary,
      isStreaming: false,
      onAction: onAction
    })
  );
})();
</script>
</body>
</html>
"""

BUNDLE_FILES = ("vendor/openui-bundle.min.js", "vendor/openui-styles.css")


def render_digest(payload: dict[str, Any], out_dir: Path, prefix: str = "feed") -> dict[str, Any]:
    """Write `<prefix>-<date>.oui` (the program) and `<prefix>-<date>.html` (the page)."""
    program = digest_to_openui(payload)
    date = str(payload.get("date") or "unknown")
    title = str((payload.get("profile") or {}).get("issue_title") or "Morning Feed")

    out_dir.mkdir(parents=True, exist_ok=True)
    program_path = out_dir / f"{prefix}-{date}.oui"
    html_path = out_dir / f"{prefix}-{date}.html"

    program_path.write_text(program, encoding="utf-8")
    # `</` inside a JSON <script> block would end the block early; `<\/` is a
    # valid JSON escape for the same character.
    program_json = json.dumps(program).replace("</", "<\\/")
    html = PAGE.replace("__TITLE__", f"{title} — {date}").replace("__PROGRAM_JSON__", program_json)
    html_path.write_text(html, encoding="utf-8")

    missing = [name for name in BUNDLE_FILES if not (out_dir / name).exists()]
    return {
        "date": date,
        "program_path": str(program_path),
        "html_path": str(html_path),
        "stats": program_stats(program),
        "missing_bundle_files": missing,
    }
