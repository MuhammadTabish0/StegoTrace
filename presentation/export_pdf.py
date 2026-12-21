"""Export the 1920x1080 StegoTrace web presentation to a crisp 10-page 16:9 PDF.

Usage (from project root or presentation/):
    python presentation/export_pdf.py
"""

from __future__ import annotations

import functools
import http.server
import subprocess
import sys
import threading
from pathlib import Path

import fitz  # PyMuPDF

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
]


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("No Chromium/Edge/Chrome browser binary found for PDF export.")


def export_presentation_pdf(
    presentation_dir: Path,
    output_pdf: Path,
    preview_dir: Path | None = None,
    expected_pages: int = 10,
) -> Path:
    browser = find_browser()
    handler = functools.partial(_QuietHandler, directory=str(presentation_dir))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        url = f"http://127.0.0.1:{port}/index.html?print=1"
        output_pdf.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--no-pdf-header-footer",
            "--virtual-time-budget=10000",
            "--window-size=1920,1080",
            f"--print-to-pdf={output_pdf}",
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0 or not output_pdf.exists():
            raise RuntimeError(f"PDF export failed (code {proc.returncode}): {proc.stderr}")
    finally:
        server.shutdown()
        server.server_close()

    doc = fitz.open(output_pdf)
    page_count = len(doc)
    print(f"Exported PDF: {output_pdf} ({page_count} pages)")
    for i, page in enumerate(doc):
        rect = page.rect
        print(f"  Page {i + 1:02d}: {rect.width:.1f} x {rect.height:.1f} pt (ratio {rect.width / rect.height:.3f})")
        if preview_dir is not None:
            preview_dir.mkdir(parents=True, exist_ok=True)
            pix = page.get_pixmap(matrix=fitz.Matrix(0.75, 0.75))
            pix.save(preview_dir / f"slide_{i + 1:02d}.png")
    doc.close()
    if page_count != expected_pages:
        raise RuntimeError(f"Expected {expected_pages} PDF pages, got {page_count}")
    return output_pdf


def main() -> None:
    pres_dir = Path(__file__).resolve().parent
    out_pdf = pres_dir / "StegoTrace_Presentation.pdf"
    preview_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    export_presentation_pdf(pres_dir, out_pdf, preview_dir=preview_dir)


if __name__ == "__main__":
    main()
