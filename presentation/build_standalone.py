"""Build a 100% self-contained single HTML file from the modular presentation sources.

Inlines all CSS, vendored Chart.js, modular JS (as a classic IIFE so double-clicking
via file:// works in any browser without CORS or a local web server), and Base64
data URIs for every embedded asset image.

Usage:
    python presentation/build_standalone.py
"""

from __future__ import annotations

import base64
import mimetypes
import re
from pathlib import Path

CSS_FILES = [
    "styles/tokens.css",
    "styles/layout.css",
    "styles/slides.css",
]

# Topologically ordered modular JS sources (dependencies first)
JS_FILES = [
    "src/data/slides.js",
    "src/visuals/Icons.js",
    "src/visuals/Diagrams.js",
    "src/visuals/Charts.js",
    "src/visuals/WebGLWaveField.js",
    "src/engine/ViewportScaler.js",
    "src/engine/DeckController.js",
    "src/renderers/SlideRenderer.js",
    "src/main.js",
]

IMPORT_RE = re.compile(r"^\s*import\s+(?:[\s\S]*?\s+from\s+)?['\"][^'\"]+['\"];?\s*$", re.M)
EXPORT_DECL_RE = re.compile(r"^(\s*)export\s+(?=(?:const|let|var|function|class)\b)", re.M)


def strip_esm(source: str) -> str:
    """Convert ES module import/export declarations into classic IIFE-safe script."""
    cleaned = IMPORT_RE.sub("", source)
    cleaned = EXPORT_DECL_RE.sub(r"\1", cleaned)
    return cleaned.strip()


def inline_asset_uris(code: str, pres_dir: Path) -> str:
    """Replace relative assets/<file> references with embedded Base64 data URIs."""
    cache: dict[str, str] = {}

    def _replace(match: re.Match[str]) -> str:
        rel_path = match.group(1)
        if rel_path not in cache:
            asset_path = pres_dir / rel_path
            if not asset_path.exists():
                raise FileNotFoundError(f"Missing referenced asset: {asset_path}")
            mime, _ = mimetypes.guess_type(asset_path.name)
            mime = mime or "application/octet-stream"
            b64 = base64.b64encode(asset_path.read_bytes()).decode("ascii")
            cache[rel_path] = f"data:{mime};base64,{b64}"
        return cache[rel_path]

    return re.sub(r"(assets/[A-Za-z0-9._-]+\.(?:png|jpg|jpeg|webp|svg))", _replace, code)


def build_standalone(pres_dir: Path, output_html: Path) -> Path:
    css_bundle = "\n\n".join(
        f"/* === {rel} === */\n" + (pres_dir / rel).read_text(encoding="utf-8")
        for rel in CSS_FILES
    )
    chart_js = (pres_dir / "vendor/chart.umd.min.js").read_text(encoding="utf-8")

    app_js_parts = []
    for rel in JS_FILES:
        raw = (pres_dir / rel).read_text(encoding="utf-8")
        app_js_parts.append(f"// === {rel} ===\n{strip_esm(raw)}")
    app_js = inline_asset_uris("\n\n".join(app_js_parts), pres_dir)

    # Escape any accidental </script> sequence inside vendored libs
    chart_js_safe = chart_js.replace("</script>", "<\\/script>")
    app_js_safe = app_js.replace("</script>", "<\\/script>")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>StegoTrace — Presentation</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link
    href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap"
    rel="stylesheet"
  />
  <style>
{css_bundle}
  </style>
</head>
<body>
  <div id="viewport-shell">
    <main id="stage" aria-label="StegoTrace 1920x1080 Presentation">
      <canvas id="webgl-bg" aria-hidden="true"></canvas>
      <div class="progress-track" aria-hidden="true">
        <div id="progress-fill" class="progress-fill"></div>
      </div>
      <div id="deck"></div>
    </main>
  </div>

  <!-- Quiet Presenter HUD -->
  <nav class="hud" aria-label="Presentation Controls">
    <button id="btn-prev" class="hud-btn" title="Previous Slide (Up / Left)"></button>
    <span id="hud-counter" class="hud-counter">01 / 10</span>
    <button id="btn-next" class="hud-btn" title="Next Slide (Down / Right / Space)"></button>
    <button id="btn-overview" class="hud-btn" title="Slide Overview (G)"></button>
    <button id="btn-notes" class="hud-btn" title="Speaker Notes (N)"></button>
    <button id="btn-fs" class="hud-btn" title="Fullscreen (F)"></button>
  </nav>

  <!-- Speaker Notes Drawer -->
  <aside id="notes-drawer" class="notes-drawer" aria-label="Speaker Notes">
    <div class="notes-label">Speaker Notes · Press N to hide</div>
    <p id="notes-text" class="notes-text"></p>
  </aside>

  <!-- Slide Overview Modal -->
  <div id="overview-modal" class="overview-modal" role="dialog" aria-label="All Slides">
    <div class="overview-head">
      <h2>All Slides · Click any slide to jump</h2>
      <button id="btn-close-overview" class="hud-btn">Close (Esc)</button>
    </div>
    <div id="overview-grid" class="overview-grid"></div>
  </div>

  <script>
{chart_js_safe}
  </script>
  <script>
(() => {{
"use strict";
{app_js_safe}
}})();
  </script>
</body>
</html>
"""

    output_html.write_text(html, encoding="utf-8")
    size_kb = output_html.stat().st_size / 1024.0
    print(f"Built standalone presentation: {output_html} ({size_kb:.1f} KB)")
    return output_html


def main() -> None:
    pres_dir = Path(__file__).resolve().parent
    build_standalone(pres_dir, pres_dir / "StegoTrace_Presentation.html")


if __name__ == "__main__":
    main()
