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
        '  <div id="ghDemoBanner" class="gh-demo-banner">'
        '<span><strong>Interaktive Vorschau</strong><span class="gh-demo-desktop-hint"> · Lokal im Browser</span> · '
        '<a href="https://github.com/moebss/ratundtat-kommunal" target="_blank" rel="noopener noreferrer">Server-Version ↗</a></span>'
        '<span class="demo-role-switch" role="group" aria-label="Rollenvorschau § 30 GO">'
        '<span class="gh-demo-role-lbl">Rolle (§ 30 GO):</span>'
        '<button type="button" class="gh-demo-role-btn" data-demo-role="vorsitz" aria-pressed="true" onclick="window.__setRatUndTatDemoRole && window.__setRatUndTatDemoRole(\'vorsitz\')">Fraktionsvorsitz</button>'
        '<button type="button" class="gh-demo-role-btn" data-demo-role="sachkundig" aria-pressed="false" onclick="window.__setRatUndTatDemoRole && window.__setRatUndTatDemoRole(\'sachkundig\')">Sachkundige Bürgerin</button>'
        '</span>'
        '<button type="button" class="gh-demo-action-btn gh-demo-reset-btn" onclick="window.__resetRatUndTatDemo && window.__resetRatUndTatDemo()">Zurücksetzen</button>'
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
