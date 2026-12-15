"""Build the static interactive GitHub Pages demo bundle in docs/ from app/static/."""

from __future__ import annotations
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "app" / "static"
DOCS = ROOT / "docs"


def main() -> None:
    (DOCS / "static").mkdir(parents=True, exist_ok=True)
    for fname in ("styles.css", "app.js", "favicon.svg"):
        shutil.copy2(SRC / fname, DOCS / "static" / fname)

    html = (SRC / "index.html").read_text(encoding="utf-8")
    html = html.replace('"/static/', '"./static/')
    demo_banner = (
        '<body>\n'
        '  <div style="background:#1b3b5f;color:#ffffff;font-size:12.5px;padding:7px 16px;text-align:center;line-height:1.4;">'
        '<strong>Interaktive Browser-Demo</strong> · Alle Änderungen bleiben lokal in deinem Browser. '
        'Für echte PDF-Haushaltspläne, Team-Sync &amp; EU-KI läuft RatUndTat auf einem deutschen Server. '
        '<a href="https://github.com/moebss/ratundtat-kommunal" target="_blank" rel="noopener noreferrer" style="color:#dbeafe;text-decoration:underline;margin-left:6px;">GitHub &amp; Hosting-Infos →</a>'
        '</div>'
    )
    html = html.replace("<body>", demo_banner, 1)
    html = html.replace(
        '<script src="./static/app.js"></script>',
        '<script src="./static/demo-mock.js"></script>\n  <script src="./static/app.js"></script>',
    )
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    print(f"GitHub Pages demo built cleanly in {DOCS} ({len(html)} chars).")


if __name__ == "__main__":
    main()
