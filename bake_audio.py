# /// script
# requires-python = ">=3.11"
# dependencies = ["edge-tts>=6.1.0"]
# ///
"""Generate baked neural TTS audio tracks for `viewers/read-aloud.html`.

Synthesizes each customer email, tool stage direction, and agent reply from
`fixtures.json` using Microsoft Edge neural voices, stitches each session into
one compact 24 kbps mono MP3 via `ffmpeg`, records exact per-sentence start/end
timestamps, and injects the base64 data URIs into `viewers/read-aloud.html`.

Usage:
    uv run bake_audio.py
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import edge_tts

ROOT = Path(__file__).resolve().parent
TARGET_VIEWER = ROOT / "viewers" / "read-aloud.html"

# Natural neural voices so each customer feels distinct from the BrightCart agent
CUSTOMER_VOICES: dict[str, tuple[str, str]] = {
    "Dana":   ("en-US-AvaNeural",     "Ava (Neural)"),
    "Leo":    ("en-GB-RyanNeural",    "Ryan (Neural)"),
    "Maya":   ("en-US-JennyNeural",   "Jenny (Neural)"),
    "Sam":    ("en-US-AndrewNeural",  "Andrew (Neural)"),
    "Priya":  ("en-GB-SoniaNeural",   "Sonia (Neural)"),
    "Chris":  ("en-US-BrianNeural",   "Brian (Neural)"),
    "Morgan": ("en-AU-WilliamNeural", "William (Neural)"),
    "Jamie":  ("en-US-AriaNeural",    "Aria (Neural)"),
    "Riley":  ("en-CA-ClaraNeural",   "Clara (Neural)"),
    "Noor":   ("en-GB-LibbyNeural",   "Libby (Neural)"),
    "Tomás":  ("en-US-GuyNeural",     "Guy (Neural)"),
    "Aisha":  ("en-AU-NatashaNeural", "Natasha (Neural)"),
}
AGENT_VOICE = ("en-US-EmmaNeural", "Emma (Neural)")
NARRATOR_VOICE = ("en-GB-ThomasNeural", "Thomas (Narrator)")


def split_sentences(raw: str) -> list[dict[str, Any]]:
    """Split text into sentences matching `read-aloud.html`'s exact UTF-16 spans."""
    out: list[dict[str, Any]] = []
    for para in re.finditer(r"[^\n]+", raw):
        p_text = para.group(0)
        p_off = para.start()
        for m in re.finditer(r"[^.!?]+(?:[.!?]+(?=\s|$)|$)", p_text):
            piece = m.group(0)
            lead = len(piece) - len(piece.lstrip())
            trimmed = piece.strip()
            if not trimmed:
                continue
            start = p_off + m.start() + lead
            end = start + len(trimmed)
            out.append({"text": trimmed, "start": start, "end": end})
    return out


def build_stage_direction(nodes: list[dict[str, Any]]) -> str:
    """Build the italic stage direction matching `read-aloud.html`."""
    tools = [n for n in nodes if n.get("node_type") == "tool_call"]
    if not tools:
        return "(No tools called.)"
    bits: list[str] = []
    for n in tools:
        name = n.get("tool_name") or n.get("name")
        out = n.get("outputs") or {}
        inp = n.get("inputs") or {}
        if name == "lookup_order":
            orders = out.get("orders") or []
            if orders:
                o = orders[0]
                bits.append(f"Looks up order {o['order_id']} ({o['product']}, ${float(o['amount_paid']):.2f}).")
            else:
                bits.append(f"Looks up {inp.get('order_id') or inp.get('email') or 'the order'}; nothing found.")
        elif name == "get_return_policy":
            pol = out.get("policy")
            if pol:
                bits.append(
                    f"Reads the {pol['category']} policy ({pol['window_days']}d window, ${float(pol['human_approval_threshold']):.0f} limit)."
                )
            else:
                bits.append(f"Looks up policy for {inp.get('category') or 'category'}; no match.")
        elif name == "check_shipping":
            bits.append(f"Checks tracking ({out.get('status') or 'checked'}).")
        elif name == "issue_refund":
            amt = f"${float(inp['amount']):.2f}" if inp.get("amount") is not None else "a refund"
            if out.get("accepted") is False:
                bits.append(f"Tries to refund {amt}. Refused: {out.get('message') or 'rejected'}.")
            else:
                bits.append(f"Issues a {amt} refund.")
        elif name == "create_replacement":
            bits.append("Tries to create a replacement; refused." if out.get("accepted") is False else "Creates a replacement order.")
        elif name == "escalate_to_human":
            bits.append("Escalates the ticket to a human agent.")
        else:
            bits.append(f"Calls {name}.")
    return f"({' '.join(bits)})"


def probe_duration(path: Path) -> float:
    """Return exact audio duration in seconds using ffprobe."""
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(res.stdout.strip())


def make_silence(path: Path, seconds: float) -> None:
    """Create a mono 22.05 kHz WAV silence gap."""
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=22050:cl=mono",
            "-t",
            f"{seconds:.3f}",
            str(path),
        ],
        check=True,
    )


async def synth_to_wav(text: str, voice: str, out_wav: Path, tmp_dir: Path, idx: int) -> float:
    """Synthesize text with edge-tts, convert to 22.05 kHz mono WAV, return duration."""
    mp3_path = tmp_dir / f"seg_{idx:03d}.mp3"
    # Strip parentheses so narrator speaks stage directions naturally
    spoken = text.strip("()")
    comm = edge_tts.Communicate(spoken, voice)
    await comm.save(str(mp3_path))
    # Do NOT use silenceremove stop_periods=1 — it truncates mid-sentence at commas/pauses.
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(mp3_path), "-ac", "1", "-ar", "22050", str(out_wav)],
        check=True,
    )
    return probe_duration(out_wav)


async def bake_session(record: dict[str, Any]) -> dict[str, Any]:
    """Synthesize all sentences of one session into a single compact MP3 data URI."""
    session = record["session"]
    nodes = record["nodes"]
    inp = session["inputs"]["turns"][0]["inputs"]
    customer_name = inp.get("customer_name") or "Customer"
    cust_voice, cust_label = CUSTOMER_VOICES.get(customer_name, ("en-US-AndrewNeural", "Andrew (Neural)"))
    reply_text = session["outputs"].get("customer_reply") or ""

    segments: list[tuple[str, str, str]] = []  # (role, text, voice)
    for s in split_sentences(inp.get("body") or ""):
        segments.append(("customer", s["text"], cust_voice))
    segments.append(("stage", build_stage_direction(nodes), NARRATOR_VOICE[0]))
    for s in split_sentences(reply_text):
        segments.append(("agent", s["text"], AGENT_VOICE[0]))

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        wavs: list[Path] = []
        durs = await asyncio.gather(
            *(synth_to_wav(txt, voice, tmp / f"clip_{i:03d}.wav", tmp, i) for i, (_, txt, voice) in enumerate(segments))
        )
        short_gap = tmp / "gap_short.wav"
        turn_gap = tmp / "gap_turn.wav"
        make_silence(short_gap, 0.22)
        make_silence(turn_gap, 0.50)

        concat_entries: list[Path] = []
        timings: list[list[float]] = []
        cursor = 0.0
        for i, ((role, _txt, _voice), dur) in enumerate(zip(segments, durs)):
            start = round(cursor, 3)
            end = round(cursor + dur, 3)
            timings.append([start, end])
            concat_entries.append(tmp / f"clip_{i:03d}.wav")
            cursor += dur
            if i < len(segments) - 1:
                next_role = segments[i + 1][0]
                if next_role != role:
                    concat_entries.append(turn_gap)
                    cursor += 0.50
                else:
                    concat_entries.append(short_gap)
                    cursor += 0.22

        concat_list = tmp / "list.txt"
        concat_list.write_text("\n".join(f"file '{p}'" for p in concat_entries), encoding="utf-8")
        out_mp3 = tmp / "session.mp3"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-ac",
                "1",
                "-ar",
                "22050",
                "-b:a",
                "24k",
                str(out_mp3),
            ],
            check=True,
        )
        mp3_bytes = out_mp3.read_bytes()
        data_uri = "data:audio/mpeg;base64," + base64.b64encode(mp3_bytes).decode("ascii")
        print(
            f"  {inp.get('ticket_id')} {customer_name:7s}: {len(segments):2d} lines, "
            f"{cursor:4.1f}s, {len(mp3_bytes) / 1024:4.1f} KB ({cust_label} / {AGENT_VOICE[1]})"
        )
        return {
            "id": session["id"],
            "customer_voice": cust_label,
            "agent_voice": AGENT_VOICE[1],
            "narrator_voice": NARRATOR_VOICE[1],
            "duration": round(cursor, 3),
            "timings": timings,
            "audio": data_uri,
        }


def inject_audio(viewer_path: Path, payload: dict[str, Any]) -> None:
    """Replace `<script id="kitaru-baked-audio" ...>` inside `read-aloud.html`."""
    html = viewer_path.read_text(encoding="utf-8")
    tag_re = re.compile(
        r'(<script\s+id="kitaru-baked-audio"\s+type="application/json">)(.*?)(</script>)',
        re.DOTALL,
    )
    if not tag_re.search(html):
        raise SystemExit(f"Missing <script id=\"kitaru-baked-audio\"> placeholder in {viewer_path}")
    dumped = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    updated = tag_re.sub(lambda m: f"{m.group(1)}\n{dumped}\n{m.group(3)}", html, count=1)
    viewer_path.write_text(updated, encoding="utf-8")


async def run(fixtures_path: Path) -> None:
    """Synthesize all fixture sessions and bake them into `viewers/read-aloud.html`."""
    data = json.loads(fixtures_path.read_text(encoding="utf-8"))
    print(f"Synthesizing neural TTS for {len(data['sessions'])} sessions...")
    baked_sessions: dict[str, Any] = {}
    for rec in data["sessions"]:
        entry = await bake_session(rec)
        baked_sessions[entry["id"]] = entry
    payload = {"engine": "Microsoft Neural TTS (pre-baked)", "sessions": baked_sessions}
    inject_audio(TARGET_VIEWER, payload)
    size_kb = TARGET_VIEWER.stat().st_size / 1024
    print(f"Done: updated {TARGET_VIEWER.name} ({size_kb:.0f} KB total).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sessions", type=Path, default=ROOT / "fixtures.json")
    args = parser.parse_args()
    asyncio.run(run(args.sessions))


if __name__ == "__main__":
    main()
