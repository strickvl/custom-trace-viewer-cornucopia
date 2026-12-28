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
uv run bake.py           # bakes cross-session data into the 5 multi-run/judge viewers
uv run bake_audio.py     # optional: regenerates pre-baked neural TTS audio in read-aloud.html
uv run build_preview.py  # writes preview.html using Kitaru's viewer runtime
```

Open `preview.html` in a browser. The page plays the MCP Apps chat host: it mounts Kitaru's real session viewer runtime inside a sandboxed iframe under the same content security policy and keeps saved notes and verdicts in local storage.

## Viewers

### See the run

| Viewer | Data | What it does |
| --- | --- | --- |
| [`symbol-string`](viewers/symbol-string.html) | Single session | Compresses the entire run into one line of SVG glyphs with refused tools struck through in red. Click any glyph to inspect and annotate its reasoning, inputs, and outputs. |
| [`comic-strip`](viewers/comic-strip.html) | Single session | Draws each step as a comic panel with a stick-figure agent. Refused tools catch fire and over-limit refunds raise a warning. Click any panel to inspect and annotate the raw step. |
| [`cost-skyline`](viewers/cost-skyline.html) | Single session | Draws LLM calls as lit-window skyline buildings (height = tokens, roof = output tokens, width = duration) above an underground tool subway rail (green stations for ok, red `×` for refused). Click any building or station to inspect and note it. |
| [`argument-sheet`](viewers/argument-sheet.html) | Single session | Flattens every tool call into a sortable spreadsheet with clickable argument pills (anchored to `/inputs/<key>`) and highlights odd or refused arguments. |
| [`pixel-office-replay`](viewers/pixel-office-replay.html) | Single session | Animates a 16-bit pixel robot walking across the office desks touched by the run (`Play`, `⏮`/`⏭`, speed `1×`/`2×`/`4×`). Past moves fade to faint footprints, refused desks flash red, and clicking any desk inspects and annotates that step. |
| [`group-chat`](viewers/group-chat.html) | Single session | Renders the trace as a workplace chat channel between the customer, the agent, and each tool bot (`OrderBot`, `PolicyBot`, `ShippingBot`, `RefundBot`, `EscalationBot`), with filter toggle, collapsible raw JSON, and saved notes shown as threaded replies. |

### Find bugs

| Viewer | Data | What it does |
| --- | --- | --- |
| [`find-the-first-wrong-step`](viewers/find-the-first-wrong-step.html) | Single session | Draws each step as visual fact chips while keeping the final reply behind a curtain (with a **Show everything** escape hatch). One click marks the first wrong step, lifts the curtain, and saves via `kitaru.answer("first_failure", ...)` when opened in a `first_failure` investigation so it feeds Kitaru's failure matrix. |
| [`said-versus-did`](viewers/said-versus-did.html) | Single session | Places reply claims on the left and tool receipts on the right, joined by SVG lines, with a **Full conversation** tab for the chronological trace. Click **Flag claim** to save a span note on those exact characters. |
| [`policy-ruler`](viewers/policy-ruler.html) | Single session | Plots days since delivery against the return window and refund amount against the approval limit on SVG rulers, plus rule tiles for duplicate refunds, final sale, and reply privacy leaks. |
| [`what-the-model-saw`](viewers/what-the-model-saw.html) | Single session | Switches across each LLM call tab to freeze the exact prompt in front of the model, badge tool results added since the prior call, and lock away later steps that had not happened yet. |
| [`tool-choice-swipe`](viewers/tool-choice-swipe.html) | Single session + queue memory | Physical swipe deck for rapid tool-choice triage (`A`/`S`/`D` or drag left/right). Swiping wrong lets you tap what the agent should have called instead, stacking discarded cards into left and right piles across the queue. |
| [`predict-the-next-step`](viewers/predict-the-next-step.html) | Single session + queue memory | Vertical timeline with upcoming steps hidden as `?` slots. Guess the next move with keys `1`–`7`; expected moves advance automatically while surprises pause for a one-click note and build a visual surprise strip. |
| [`inspectors-desk`](viewers/inspectors-desk.html) | Single session | Printed five-rule BrightCart policy booklet on the left, full ticket dossier on the right (customer email, verified order/policy/action facts, selectable agent reply), and rubber stamps (`A` approve, `H` hold, `D` deny) that ink the dossier and save the verdict. |

### Judge tone and wording

| Viewer | Data | What it does |
| --- | --- | --- |
| [`customers-chair`](viewers/customers-chair.html) | Single session + queue memory | Shows only the customer email and the agent's reply, with internal steps folded away. Rate the reply with one of five faces, paint phrases that grate or land well, and after five ratings see what the low-rated replies have in common. |
| [`tone-map`](viewers/tone-map.html) | Single session + queue memory | Place each reply on a 2D square (`Stiff`↔`Human` by `Cold`↔`Warm`) with dot size scaled to word count. Clicking saves the tone note, infers the verdict from the zone, and draws a tone cloud plus average crosshair after five placements. |
| [`red-pen-wall`](viewers/red-pen-wall.html) | Single session + queue memory | Proofreader's sheet with the red pen already in your hand: drag across words to save span notes immediately (`R` red, `G` green). Offending phrases drop onto a newspaper-clipping wall sized by how often they recur. |
| [`rewrite-it`](viewers/rewrite-it.html) | Single session | Borderless editorial page for rewriting the reply into what you would actually send, paired with a DNA edit strip and live word-level tracked changes (auto-saves as you pause, `Esc` reverts). |
| [`which-would-you-rather-receive`](viewers/which-would-you-rather-receive.html) | Baked comparison | Blind pairwise A/B judgment of two serif letter replies with zero rubric (`1`–`4` keys). Picking flips both cards, drops a wax seal on the winner, and builds a tally of your picks so far. |
| [`read-aloud`](viewers/read-aloud.html) | Pre-baked neural audio + live fallback | Screenplay table-read of the customer email, optional tool stage directions, and agent reply with pre-baked neural voices (and filtered natural browser voices on live sessions). Press `W` at any jarring phrase to drop a red timestamped wince span note without stopping playback. |

### Compare and patterns

| Viewer | Data | What it does |
| --- | --- | --- |
| [`diff-against-good`](viewers/diff-against-good.html) | Baked reference | Stacks a known-good reference run above the current session as two rail tracks that bend apart at the first divergence with a movable red map pin, plus a word-level reply diff below. |
| [`failure-bingo`](viewers/failure-bingo.html) | Single session + queue memory | Printed 4×4 `Failure Bingo` card stamped with a giant bingo dauber cursor and translucent red ink marks (plus a `+ New failure mode` square) beside a saturation meter tracking how many new failure types each visited session uncovers. |
| [`route-map`](viewers/route-map.html) | Baked batch | Hand-laid-out transit diagram of every tool transition across the batch, with line width and `×N` labels for run counts, red loop-the-loops on repeated calls, clickable runs per station or segment, and pushpin flags on the map. |

### Calibrate judges and build checks

| Viewer | Data | What it does |
| --- | --- | --- |
| [`beat-the-judge`](viewers/beat-the-judge.html) | Baked judge + queue memory | Judge Pass or Fail (`P`/`F`) while the LLM judge's ruling sits face down; your click stamps your call, flips the judge's card, flags disagreements, and builds an honest 2×2 scorecard. |
| [`judge-on-trial`](viewers/judge-on-trial.html) | Baked judge | Numbered transcript of the LLM judge's rationale paired with raw trace exhibits. Mark each sentence `Wrong` or `Accurate`, click an exhibit to cite a contradiction, and record whether the judge got it right without altering the agent's verdict. |
| [`from-notes-to-a-check`](viewers/from-notes-to-a-check.html) | Single session + queue memory | Pick one spotted bug or saved note from the session and turn that single finding into one focused check: a runnable `pytest` assertion for deterministic tool/policy rules or a pass/fail LLM judge rubric for tone and wording, tested live on this session and across sessions visited in this sitting. |

## Prototypes

`prototypes/` holds standalone pages that are not Kitaru viewers and are kept out of `viewers/` so Kitaru does not discover them. [`prototypes/HANDOFF.md`](prototypes/HANDOFF.md) records the thinking behind them and what is still open.

| Prototype | What it does |
| --- | --- |
| [`eink-step-marker`](prototypes/eink-step-marker.html) | Mock-up of a small e-ink desk device for marking one step of a run right or wrong, with three keys and a knob. It shows the steps that led up to the step, hides what happened next until you mark it, then shows what a checker thought. Open the file in a browser; its sample queue is adapted from `fixtures.json` and the checker scores are invented. |
| [`touch-step-marker`](prototypes/touch-step-marker.html) | The same step-marking flow as a minimal touch page for a tablet: tap a step to open it, then tap Wrong, Skip or Right. Same sample queue and invented checker scores. |
