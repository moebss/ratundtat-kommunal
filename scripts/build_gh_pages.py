"""Build the static interactive GitHub Pages demo bundle in docs/ from app/static/."""

from __future__ import annotations
import hashlib
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "app" / "static"
DOCS = ROOT / "docs"


def main() -> None:
    (DOCS / "static").mkdir(parents=True, exist_ok=True)
    for fname in ("styles.css", "app.js", "favicon.svg"):
        shutil.copy2(SRC / fname, DOCS / "static" / fname)

    css_hash = hashlib.sha256((DOCS / "static" / "styles.css").read_bytes()).hexdigest()[:8]
    js_hash = hashlib.sha256((DOCS / "static" / "app.js").read_bytes()).hexdigest()[:8]
    mock_hash = hashlib.sha256((DOCS / "static" / "demo-mock.js").read_bytes()).hexdigest()[:8]

    html = (SRC / "index.html").read_text(encoding="utf-8")
    html = html.replace('"/static/', '"./static/')
    html = re.sub(r'\./static/styles\.css(?:\?v=[^"]*)?', f"./static/styles.css?v={css_hash}", html)
    html = re.sub(r'\./static/app\.js(?:\?v=[^"]*)?', f"./static/app.js?v={js_hash}", html)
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
    html = re.sub(
        r'<script src="\./static/app\.js\?v=[^"]+"></script>',
        f'<script src="./static/demo-mock.js?v={mock_hash}"></script>\n  <script src="./static/app.js?v={js_hash}"></script>',
        html,
    )
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    print(f"GitHub Pages demo built cleanly in {DOCS} ({len(html)} chars).")


if __name__ == "__main__":
    main()
