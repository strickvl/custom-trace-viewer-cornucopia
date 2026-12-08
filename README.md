# Custom Trace Viewer Cornucopia

A collection of single-file HTML custom trace viewers for [Kitaru](https://kitaru.ai), each offering a different way to read, judge, and annotate the same AI agent traces.

Every file in `viewers/` follows Kitaru's custom trace viewer contract: one self-contained HTML file with inline CSS and JavaScript, no network calls, and real Kitaru notes and verdicts saved back through `window.kitaru`.

## Use directly with Kitaru

All viewer files live flat under `viewers/` so Kitaru discovers every one of them without copying files:

```bash
kitaru-mcp --viewers-dir /path/to/custom-trace-viewer-cornucopia/viewers
```

Or test one viewer against a running Kitaru server with Kitaru's official preview and anchor checker:

```bash
python -m kitaru.mcp.viewer_preview \
  --server http://127.0.0.1:8000 \
  --viewers-dir ./viewers \
  --viewer customers-chair \
  --session <SESSION_ID> \
  --check
```

## Try offline without a server

Generate the sample BrightCart returns fixtures and bundle the offline preview page:

```bash
uv run fixtures.py       # writes fixtures.json
uv run build_preview.py  # writes preview.html using Kitaru's viewer runtime
```

Open `preview.html` in a browser. The page plays the MCP Apps chat host: it mounts Kitaru's real session viewer runtime inside a sandboxed iframe under the same content security policy and keeps saved notes and verdicts in local storage.

## Viewers

### See the run

| Viewer | Data | What it does |
| --- | --- | --- |
| [`symbol-string`](viewers/symbol-string.html) | Single session | Compresses the entire run into one line of SVG glyphs with refused tools struck through in red. Click any glyph to inspect its reasoning, inputs, and outputs, and save a note on that step. |
| [`comic-strip`](viewers/comic-strip.html) | Single session | Draws each step as a comic panel with a stick-figure agent. Refused tools catch fire and over-limit refunds raise a warning. Click any panel to inspect the raw step and note it. |

### Find bugs

| Viewer | Data | What it does |
| --- | --- | --- |
| [`said-versus-did`](viewers/said-versus-did.html) | Single session | Places reply claims on the left and tool receipts on the right, joined by SVG lines. Unbacked promises, contradicted refunds, and leaked internal details glow red; click **Flag claim** to save a span note on those exact characters. |
| [`find-the-first-wrong-step`](viewers/find-the-first-wrong-step.html) | Single session | Lists every step in order while keeping the final reply behind a curtain (with a **Show everything** escape hatch). Pick the earliest wrong step to lift the curtain; saves via `kitaru.answer("first_failure", ...)` when opened in a `first_failure` investigation so it feeds Kitaru's failure matrix. |

### Judge tone and wording

| Viewer | Data | What it does |
| --- | --- | --- |
| [`customers-chair`](viewers/customers-chair.html) | Single session + queue memory | Shows only the customer email and the agent's reply, with internal steps folded away. Rate the reply with one of five faces, paint phrases that grate or land well, and after five ratings see what the low-rated replies have in common. |

More viewers coming across all five categories: **See the run**, **Find bugs**, **Judge tone and wording**, **Compare and patterns**, and **Calibrate judges and build checks**.
