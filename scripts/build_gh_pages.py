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
    html = html.replace(
        '<script src="./static/app.js"></script>',
        '<script src="./static/demo-mock.js"></script>\n  <script src="./static/app.js"></script>',
    )
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    print(f"GitHub Pages demo built cleanly in {DOCS} ({len(html)} chars).")


if __name__ == "__main__":
    main()
