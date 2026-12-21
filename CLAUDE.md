# Custom Trace Viewer Cornucopia

See `README.md` for what each viewer does and how to preview them.

- **Don't print `viewers/read-aloud.html` whole.** One line holds about 2.4 MB of base64 audio. Search the file with `grep -n PATTERN viewers/read-aloud.html | cut -c1-200`, then read line ranges that skip the line after `<script id="kitaru-baked-audio">`.
- **Don't hand-edit generated data.** `bake.py` overwrites the `<script id="kitaru-baked">` block in five viewers, and `bake_audio.py` overwrites `<script id="kitaru-baked-audio">` in `read-aloud.html`. The rest of each viewer is hand-written. To change generated data, edit `fixtures.py` or the bake script, then run `fixtures.py`, `bake.py`, `bake_audio.py` (only if a ticket's email, tool steps or reply changed) and `build_preview.py`, in that order.
- **The mistakes in `fixtures.py` are deliberate.** Each ticket's `planted` field names what a reviewer should notice, and the flawed agent prompt in `INSTRUCTIONS` causes some of them. `JUDGE_RULINGS` in `bake.py` gets some cases wrong on purpose too. Don't correct any of these as a side effect of other work.
- **Viewers share no source file.** Each is one self-contained HTML file with no network calls, so common code is copied between them. When you fix a bug in one, check whether the others have it too.
