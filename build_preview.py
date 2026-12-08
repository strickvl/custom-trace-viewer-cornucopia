# /// script
# requires-python = ">=3.11"
# dependencies = ["kitaru>=0.29.0"]
# ///
"""Bundle the viewers and fixture sessions into one offline preview page.

The real preview (`python -m kitaru.mcp.viewer_preview`) needs a running Kitaru
server. This script bundles Kitaru's own session viewer runtime (loaded from
the installed `kitaru` package, or from `--kitaru-ui PATH`), every viewer in
`viewers/`, and `fixtures.json` into a single `preview.html` you can open in
any browser. Notes and verdicts stay in local storage.

Run: `uv run build_preview.py` (writes `preview.html`).
"""

import argparse
import base64
import json
import os
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path

HERE = Path(__file__).parent
# The MCP Apps default policy, as `kitaru.mcp.viewer_preview` applies it.
CSP = (
    "default-src 'none'; script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "media-src 'self' data:; connect-src 'none'"
)


def resolve_ui_root(kitaru_ui: Path | None) -> Path | Traversable:
    """Return the Kitaru MCP UI folder, preferring an explicit path when given."""
    if kitaru_ui is not None:
        return kitaru_ui
    env_dir = os.environ.get("KITARU_UI_DIR")
    if env_dir:
        return Path(env_dir)
    return files("kitaru.mcp") / "ui"


def load_session_viewer_page(ui_root: Path | Traversable) -> str:
    """Assemble Kitaru's session viewer page the way the MCP server serves it."""
    logo = base64.b64encode((ui_root / "kitaru-logo.svg").read_bytes()).decode()
    page = (ui_root / "session_viewer.html").read_text(encoding="utf-8")
    runtime = (ui_root / "kitaru-viewer.js").read_text(encoding="utf-8")
    page = page.replace("{{KITARU_LOGO}}", f"data:image/svg+xml;base64,{logo}").replace(
        "/*{{KITARU_VIEWER_RUNTIME}}*/", runtime
    )
    return page.replace(
        "<head>",
        f'<head>\n<meta http-equiv="Content-Security-Policy" content="{CSP}">',
        1,
    )


def load_viewers(ui_root: Path | Traversable) -> dict[str, str]:
    """Read every viewer in `viewers/`, plus Kitaru's built-in default."""
    viewers = {
        path.stem: path.read_text(encoding="utf-8")
        for path in sorted((HERE / "viewers").glob("*.html"))
    }
    return viewers | {
        "default": (ui_root / "viewers" / "default.html").read_text(encoding="utf-8")
    }


def main() -> None:
    """Write `preview.html` next to this file."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--kitaru-ui",
        type=Path,
        default=None,
        help="Path to a local Kitaru `src/kitaru/mcp/ui` folder instead of the installed `kitaru` package.",
    )
    args = parser.parse_args()
    ui_root = resolve_ui_root(args.kitaru_ui)
    fixtures = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
    data = {
        "page": load_session_viewer_page(ui_root),
        "viewers": load_viewers(ui_root),
        "fixtures": fixtures,
    }
    # "</" inside a script block would end it early, so it is escaped.
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    host = (HERE / "preview_host.html").read_text(encoding="utf-8")
    target = HERE / "preview.html"
    target.write_text(host.replace("/*{{PREVIEW_DATA}}*/", payload), encoding="utf-8")
    size_kb = target.stat().st_size // 1024
    print(f"Wrote {target} ({size_kb} KB) with viewers: {', '.join(data['viewers'])}")


if __name__ == "__main__":
    main()
