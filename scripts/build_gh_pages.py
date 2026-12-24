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
        '  <div id="ghDemoBanner" style="background:#1b3b5f;color:#ffffff;font-size:14px;padding:7px 14px;display:flex;justify-content:center;align-items:center;gap:10px;flex-wrap:wrap;text-align:center;line-height:1.4;">'
        '<span><strong>Interaktive Demo</strong> · Daten bleiben lokal im Browser. '
        '<a href="https://github.com/moebss/ratundtat-kommunal" target="_blank" rel="noopener noreferrer" style="color:#f4d58d;text-decoration:underline;margin-left:4px;">Infos &amp; Server-Betrieb →</a></span>'
        '<span class="demo-role-switch" role="group" aria-label="Rollenvorschau § 30 GO" style="display:inline-flex;align-items:center;gap:5px;flex-wrap:wrap;justify-content:center;background:rgba(255,255,255,0.08);border:1px solid rgba(255,255,255,0.22);border-radius:999px;padding:3px 6px;">'
        '<span style="font-size:12px;color:#dbe7f5;padding:0 4px;">Ansicht:</span>'
        '<button type="button" data-demo-role="vorsitz" aria-pressed="true" onclick="window.__setRatUndTatDemoRole && window.__setRatUndTatDemoRole(\'vorsitz\')" style="background:#f4d58d;color:#1b3b5f;border:1px solid #f4d58d;border-radius:999px;padding:3px 10px;cursor:pointer;font-size:12.5px;font-weight:700;line-height:1.3;">Fraktionsvorsitz</button>'
        '<button type="button" data-demo-role="sachkundig" aria-pressed="false" onclick="window.__setRatUndTatDemoRole && window.__setRatUndTatDemoRole(\'sachkundig\')" style="background:rgba(255,255,255,0.12);color:#ffffff;border:1px solid rgba(255,255,255,0.3);border-radius:999px;padding:3px 10px;cursor:pointer;font-size:12.5px;font-weight:500;line-height:1.3;">Sachkundige Bürgerin (§ 30 GO)</button>'
        '</span>'
        '<button type="button" onclick="window.__resetRatUndTatDemo && window.__resetRatUndTatDemo()" style="background:rgba(244,213,141,0.18);border:1px solid rgba(244,213,141,0.55);color:#fff7e0;border-radius:6px;padding:3px 10px;cursor:pointer;font-size:13px;font-weight:600;line-height:1.3;">Zurücksetzen ↺</button>'
        '<button type="button" onclick="this.parentElement.remove()" aria-label="Hinweis ausblenden" style="background:rgba(255,255,255,0.14);border:1px solid rgba(255,255,255,0.3);color:#fff;border-radius:6px;padding:3px 9px;cursor:pointer;font-size:13px;line-height:1.3;">×</button>'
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
