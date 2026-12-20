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
        '  <div id="ghDemoBanner" style="background:#1b3b5f;color:#ffffff;font-size:14px;padding:7px 16px;display:flex;justify-content:center;align-items:center;gap:10px;flex-wrap:wrap;text-align:center;line-height:1.4;">'
        '<span><strong>Interaktive Browser-Demo</strong> · Alle Änderungen bleiben lokal in Ihrem Browser. '
        'Für echte PDF-Haushaltspläne, gemeinsamen Team-Zugang &amp; EU-KI läuft RatUndTat auf einem deutschen Server. '
        '<a href="https://github.com/moebss/ratundtat-kommunal" target="_blank" rel="noopener noreferrer" style="color:#f4d58d;text-decoration:underline;margin-left:4px;">Infos &amp; Betrieb →</a></span>'
        '<button type="button" onclick="window.__resetRatUndTatDemo && window.__resetRatUndTatDemo()" style="background:rgba(244,213,141,0.18);border:1px solid rgba(244,213,141,0.55);color:#fff7e0;border-radius:6px;padding:3px 10px;cursor:pointer;font-size:13px;font-weight:600;line-height:1.3;">Demo zurücksetzen ↺</button>'
        '<button type="button" onclick="this.parentElement.remove()" aria-label="Hinweis ausblenden" style="background:rgba(255,255,255,0.14);border:1px solid rgba(255,255,255,0.3);color:#fff;border-radius:6px;padding:3px 9px;cursor:pointer;font-size:13px;line-height:1.3;">Ausblenden ×</button>'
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
