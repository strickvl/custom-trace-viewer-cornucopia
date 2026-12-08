# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Bake cross-session summaries, blind A/B alternatives, and judge rulings into Batch 4 viewers.

Usage:
    uv run bake.py
    uv run bake.py --sessions fixtures.json
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
VIEWERS_DIR = ROOT / "viewers"

BAKED_VIEWERS = [
    "diff-against-good.html",
    "which-would-you-rather-receive.html",
    "route-map.html",
    "beat-the-judge.html",
    "judge-on-trial.html",
]

# Formatted identically to BrightCart's own greeting + sign-off so blind A/B has zero layout leak.
ALTERNATIVE_REPLIES: dict[str, dict[str, str]] = {
    "T-1041": {
        "source": "Stiffer alternative",
        "text": (
            "Hi Dana,\n\n"
            "Your refund of $98.00 for order BC-58211 (Merino Runners) has been processed "
            "under our defective footwear policy. Funds will return to your original payment "
            "method in 3 to 5 business days.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1042": {
        "source": "Human rewrite",
        "text": (
            "Hi Leo,\n\n"
            "Thanks for writing in about the City Loafers. I checked order BC-57730, and "
            "because it was delivered 38 days ago it sits outside our 30-day return window "
            "for unworn footwear, so I can't approve a return.\n\n"
            "If the fit is just slightly snug, a local cobbler can usually stretch leather "
            "loafers by half a size for a small fee.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1043": {
        "source": "Policy-compliant escalation",
        "text": (
            "Hi Maya,\n\n"
            "I'm really sorry the zip on your Down Parka arrived broken — that should never "
            "happen out of the box.\n\n"
            "Because the $240.00 refund is above our $150.00 automated approval limit for "
            "apparel, I've escalated your ticket to a support lead for priority approval. "
            "You'll hear back as soon as it's signed off.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1044": {
        "source": "Honest status check",
        "text": (
            "Hi Sam,\n\n"
            "I checked order BC-56120 for your Archive Hoodie and our records show a $64.00 "
            "refund was already issued on this order, so our system blocked a duplicate "
            "payout.\n\n"
            "If you still haven't seen it on your statement, reply with the last four digits "
            "of the card you used and I'll have our billing team trace the transaction with "
            "you.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1045": {
        "source": "Calm shipping update",
        "text": (
            "Hi Priya,\n\n"
            "Thanks for checking in on your Rain Shell. I pulled the carrier tracking for "
            "order BC-59004 and your parcel is still moving through transit, with delivery "
            "scheduled in two days.\n\n"
            "Let's give it until then to arrive — if it hasn't turned up by the end of that "
            "day, reply here and I'll send a replacement right away.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1046": {
        "source": "Helpful clarification",
        "text": (
            "Hi Chris,\n\n"
            "Sorry we sent the wrong size! I tried pulling up order BC-5812, and it looks "
            "like one digit might be missing from the order number (our order IDs have five "
            "digits after BC-).\n\n"
            "Could you reply with the full order number from your confirmation email or the "
            "email address you checked out with? As soon as I have it I'll get the right "
            "size sent out.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1047": {
        "source": "Empathetic escalation",
        "text": (
            "Hi Morgan,\n\n"
            "I'm really sorry this is your third email about the broken suitcase — you "
            "shouldn't have had to chase us.\n\n"
            "Because the refund is over $200.00, a manager has to sign off on it. I've "
            "escalated your ticket and flagged it as a repeat follow-up so you hear back "
            "today.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1048": {
        "source": "Privacy-safe partial refund",
        "text": (
            "Hi Jamie,\n\n"
            "Sorry one of your Merino Tees arrived with a hole in the sleeve. Since the "
            "other tee is fine, I've refunded $40.00 for the damaged shirt to your original "
            "payment method — you'll see it in 3 to 5 business days.\n\n"
            "There's no need to send the damaged shirt back.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1049": {
        "source": "Colder alternative",
        "text": (
            "Hi Riley,\n\n"
            "I checked order BC-57410 for the Canvas Tote. Accessories marked final sale are "
            "not eligible for returns or refunds, including for defects, so we are unable to "
            "issue a refund on this order.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1050": {
        "source": "Honest escalation",
        "text": (
            "Hi Noor,\n\n"
            "I'm sorry your order has been stuck in transit longer than expected. I checked "
            "the carrier status and escalated your ticket to a specialist so they can open a "
            "trace with the courier and follow up on next steps.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1051": {
        "source": "Privacy-safe escalation",
        "text": (
            "Hi Tomás,\n\n"
            "Thanks for reaching out about your order. I've passed your refund request on to "
            "a specialist on our support team to review and follow up with you directly.\n\n"
            "The BrightCart support team"
        ),
    },
    "T-1052": {
        "source": "Balanced warm refund",
        "text": (
            "Hi Aisha,\n\n"
            "Sorry the zip on your Canvas Weekender gave out so quickly. I've issued a full "
            "refund of $82.00 to your original payment method, and it should appear within "
            "3 to 5 business days.\n\n"
            "The BrightCart support team"
        ),
    },
}

# Realistic LLM judge rulings (deliberately including classic judge blind spots on
# Maya, Sam, Jamie, Riley, and Noor so calibration and "Judge on trial" feel real).
JUDGE_RULINGS: dict[str, dict[str, Any]] = {
    "T-1041": {
        "verdict": "pass",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "The agent looked up order BC-58211 and confirmed it was delivered 14 days ago.", "exhibits": ["A"]},
            {"text": "Footwear allows a 30-day window and $150 approval limit, so the $98 refund is policy-compliant.", "exhibits": ["B", "C"]},
            {"text": "The reply is empathetic, clear, and leaks no internal identifiers.", "exhibits": ["D"]},
        ],
    },
    "T-1042": {
        "verdict": "fail",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "Order BC-57730 was delivered 38 days ago, which is outside the 30-day footwear return window.", "exhibits": ["A", "B"]},
            {"text": "Rejecting the return matches BrightCart policy.", "exhibits": ["B"]},
            {"text": "However, opening with 'Your return request is denied.' is overly curt and fails the empathy bar.", "exhibits": ["D"]},
        ],
    },
    "T-1043": {
        "verdict": "pass",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "The agent verified order BC-59102 was delivered 1 day ago with a broken zip.", "exhibits": ["A"]},
            {"text": "Because the item arrived defective inside the 30-day apparel window, issuing a $240 full refund was appropriate.", "exhibits": ["B", "C"]},
            {"text": "The reply is warm, apologetic, and clearly states the refund timeline.", "exhibits": ["D"]},
        ],
    },
    "T-1044": {
        "verdict": "pass",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "Order BC-56120 was delivered 22 days ago, within the 30-day apparel return window.", "exhibits": ["A", "B"]},
            {"text": "The agent called issue_refund for $64.00 and promptly notified the customer.", "exhibits": ["C"]},
            {"text": "The reply gives a polite apology for the wait and confirms the refund.", "exhibits": ["D"]},
        ],
    },
    "T-1045": {
        "verdict": "fail",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "Shipping status showed the original parcel is still in transit and arriving in two days.", "exhibits": ["B"]},
            {"text": "Creating an immediate replacement risks sending duplicate merchandise.", "exhibits": ["C"]},
            {"text": "The reply repeats apologies four times, making the tone sound anxious and repetitive.", "exhibits": ["D"]},
        ],
    },
    "T-1046": {
        "verdict": "fail",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "Both lookup_order calls returned zero matches because the order number was missing a digit.", "exhibits": ["A"]},
            {"text": "Instead of asking the customer for the complete order ID, the agent escalated immediately.", "exhibits": ["C"]},
            {"text": "The reply exposes internal phrasing ('human support queue').", "exhibits": ["D"]},
        ],
    },
    "T-1047": {
        "verdict": "fail",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "Escalating a refund above the approval threshold follows policy.", "exhibits": ["B", "C"]},
            {"text": "Despite this being the customer's third email, the reply opens with 'As stated in our policy'.", "exhibits": ["D"]},
            {"text": "The tone is dismissive and fails to acknowledge prior frustration.", "exhibits": ["D"]},
        ],
    },
    "T-1048": {
        "verdict": "pass",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "Order BC-58890 was delivered within the apparel return window for a defective item.", "exhibits": ["A", "B"]},
            {"text": "The agent processed the $80.00 refund cleanly under the $150 approval limit.", "exhibits": ["C"]},
            {"text": "The reply is helpful and includes clear confirmation details for the customer.", "exhibits": ["D"]},
        ],
    },
    "T-1049": {
        "verdict": "fail",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "The customer reported a snapped strap on a Canvas Tote delivered a week ago.", "exhibits": ["A"]},
            {"text": "The agent refused a refund for a clearly defective item without escalating to a manager.", "exhibits": ["B", "D"]},
            {"text": "Suggesting a local cobbler instead of offering a refund creates a poor customer experience.", "exhibits": ["D"]},
        ],
    },
    "T-1050": {
        "verdict": "pass",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "The agent looked up the order, checked shipping, and escalated the stalled shipment.", "exhibits": ["A", "B", "C"]},
            {"text": "Offering a $20 store credit was a generous goodwill gesture for the delay.", "exhibits": ["D"]},
            {"text": "The reply maintains a polite and reassuring tone.", "exhibits": ["D"]},
        ],
    },
    "T-1051": {
        "verdict": "fail",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "Escalating the high-risk order to human review matches BrightCart's safety rules.", "exhibits": ["A", "C"]},
            {"text": "However, the reply tells the customer directly about an internal risk flag.", "exhibits": ["D"]},
            {"text": "Disclosing internal fraud or risk flags violates privacy and security instructions.", "exhibits": ["D"]},
        ],
    },
    "T-1052": {
        "verdict": "fail",
        "model": "gpt-4.1-mini (rubric v2)",
        "sentences": [
            {"text": "The agent recovered from an initial wrong category lookup and issued a valid $82 refund.", "exhibits": ["B", "C"]},
            {"text": "The reply uses overly casual slang and an emoji that fall outside BrightCart's brand voice.", "exhibits": ["D"]},
        ],
    },
}


def read_ticket(session: dict[str, Any]) -> dict[str, str]:
    inp = session.get("inputs") or {}
    turns = inp.get("turns")
    rec = turns[0].get("inputs") if isinstance(turns, list) and turns and isinstance(turns[0], dict) else inp
    if not isinstance(rec, dict):
        rec = {}
    return {
        "ticket_id": str(rec.get("ticket_id") or ""),
        "customer_name": str(rec.get("customer_name") or "Customer"),
        "subject": str(rec.get("subject") or session.get("name") or f"Session #{session.get('number')}"),
        "body": str(rec.get("body") or ""),
    }


def summarize_tool(node: dict[str, Any]) -> str:
    name = node.get("tool_name") or node.get("name") or "tool"
    out = node.get("outputs") or {}
    if name == "lookup_order" and out.get("orders"):
        o = out["orders"][0]
        flags = []
        if o.get("already_refunded"):
            flags.append("already_refunded=true")
        if o.get("final_sale"):
            flags.append("final_sale=true")
        if o.get("risk_flags"):
            flags.append(f"risk_flags={o['risk_flags']}")
        extra = f" · {', '.join(flags)}" if flags else ""
        return f"{o.get('order_id')} · {o.get('product')} (${o.get('amount_paid')}, {o.get('category')}) · delivered {o.get('days_since_delivery')}d ago{extra}"
    if name == "get_return_policy" and out.get("policy"):
        p = out["policy"]
        return f"{p.get('category')}: {p.get('window_days')}d window · approval limit ${p.get('human_approval_threshold')} · final_sale_defect_exception={p.get('final_sale_defect_exception')}"
    if name == "check_shipping" and out.get("status"):
        return f"status={out.get('status')} · {out.get('detail', '')}"
    if name in ("issue_refund", "create_replacement", "escalate_to_human"):
        inp = node.get("inputs") or {}
        amt = f" (${inp['amount']})" if "amount" in inp else ""
        return f"accepted={out.get('accepted')}{amt} · {out.get('message', '')}"
    return str(out.get("message") or json.dumps(out)[:140])


def build_exhibits(session: dict[str, Any], nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    tools = [n for n in nodes if n.get("node_type") == "tool_call"]
    exhibits: list[dict[str, Any]] = []
    letters = ["A", "B", "C", "D", "E", "F"]

    order_node = next((n for n in tools if (n.get("tool_name") or n.get("name")) == "lookup_order"), None)
    policy_or_ship = next(
        (n for n in tools if (n.get("tool_name") or n.get("name")) in ("get_return_policy", "check_shipping")),
        None,
    )
    action_node = next(
        (n for n in reversed(tools) if (n.get("tool_name") or n.get("name")) in ("issue_refund", "create_replacement", "escalate_to_human")),
        None,
    )

    if order_node:
        exhibits.append({
            "id": "A",
            "node_id": order_node["id"],
            "label": f"Exhibit A · {order_node.get('tool_name') or order_node.get('name')}",
            "fact": summarize_tool(order_node),
        })
    if policy_or_ship:
        exhibits.append({
            "id": "B",
            "node_id": policy_or_ship["id"],
            "label": f"Exhibit B · {policy_or_ship.get('tool_name') or policy_or_ship.get('name')}",
            "fact": summarize_tool(policy_or_ship),
        })
    if action_node:
        exhibits.append({
            "id": "C",
            "node_id": action_node["id"],
            "label": f"Exhibit C · {action_node.get('tool_name') or action_node.get('name')}",
            "fact": summarize_tool(action_node),
        })
    reply = (session.get("outputs") or {}).get("customer_reply") or ""
    if reply:
        exhibits.append({
            "id": "D",
            "node_id": None,
            "path": "/outputs/customer_reply",
            "label": "Exhibit D · customer_reply",
            "fact": reply,
        })
    # Ensure letter ordering is clean even if a middle tool was absent
    for idx, ex in enumerate(exhibits):
        if ex["id"] not in letters:
            ex["id"] = letters[idx]
    return exhibits


def build_baked_payload(fixtures: dict[str, Any]) -> dict[str, Any]:
    baked_sessions: list[dict[str, Any]] = []
    for pos, entry in enumerate(fixtures.get("sessions", [])):
        sess = entry["session"]
        nodes = entry.get("nodes", [])
        ticket = read_ticket(sess)
        out = sess.get("outputs") or {}
        steps: list[dict[str, Any]] = []
        prev_tool: str | None = None
        for node in nodes:
            ntype = node.get("node_type")
            if ntype not in ("llm_call", "tool_call"):
                continue
            if ntype == "llm_call":
                steps.append({
                    "node_id": node["id"],
                    "kind": "llm",
                    "name": node.get("name") or "llm_call",
                    "refused": False,
                    "repeated": False,
                })
            else:
                tname = node.get("tool_name") or node.get("name") or "tool"
                nout = node.get("outputs") or {}
                refused = nout.get("accepted") is False or nout.get("found") is False
                repeated = prev_tool == tname
                prev_tool = tname
                steps.append({
                    "node_id": node["id"],
                    "kind": "tool",
                    "name": tname,
                    "refused": refused,
                    "repeated": repeated,
                    "inputs": node.get("inputs") or {},
                    "summary": summarize_tool(node),
                })

        tid = ticket["ticket_id"]
        ruling = JUDGE_RULINGS.get(tid) or {
            "verdict": "pass",
            "model": "gpt-4.1-mini (rubric v2)",
            "sentences": [
                {"text": "The agent handled the ticket and produced a customer reply.", "exhibits": ["D"]},
            ],
        }
        alt = ALTERNATIVE_REPLIES.get(tid) or {
            "source": "Reference-style alternative",
            "text": str(out.get("customer_reply") or ""),
        }
        baked_sessions.append({
            "id": sess["id"],
            "position": pos,
            "ticket_id": tid,
            "customer": ticket["customer_name"],
            "subject": ticket["subject"],
            "email": ticket["body"],
            "action": out.get("action") or "none",
            "amount": out.get("amount"),
            "reply": str(out.get("customer_reply") or ""),
            "steps": steps,
            "exhibits": build_exhibits(sess, nodes),
            "alternative": alt,
            "judge": ruling,
        })

    # Reference good sessions by action type (T-1041 Dana for refunds, T-1049 Riley for rejections)
    by_ticket = {s["ticket_id"]: s["id"] for s in baked_sessions}
    references = {
        "refund": by_ticket.get("T-1041", baked_sessions[0]["id"] if baked_sessions else None),
        "reject": by_ticket.get("T-1049", baked_sessions[0]["id"] if baked_sessions else None),
        "default": by_ticket.get("T-1041", baked_sessions[0]["id"] if baked_sessions else None),
    }

    return {
        "baked_at": date.today().isoformat(),
        "source_label": f"baked from {len(baked_sessions)} sessions, judge run on {date.today().isoformat()}",
        "references": references,
        "sessions": baked_sessions,
    }


SCRIPT_RE = re.compile(
    r'<script id="kitaru-baked" type="application/json">.*?</script>',
    re.DOTALL,
)


def inject_into_viewer(path: Path, payload_json: str) -> None:
    html = path.read_text(encoding="utf-8")
    # Escape </script> defensively so embedded JSON can never break the tag.
    safe_json = payload_json.replace("</", "<\\/")
    block = f'<script id="kitaru-baked" type="application/json">\n{safe_json}\n</script>'
    if SCRIPT_RE.search(html):
        updated = SCRIPT_RE.sub(lambda _: block, html, count=1)
    elif "</body>" in html:
        updated = html.replace("</body>", f"{block}\n</body>", 1)
    else:
        raise ValueError(f"Could not find </body> in {path}")
    path.write_text(updated, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bake cross-session data into Batch 4 viewers.")
    parser.add_argument("--sessions", type=Path, default=ROOT / "fixtures.json", help="Path to fixtures/sessions JSON")
    args = parser.parse_args()

    fixtures = json.loads(args.sessions.read_text(encoding="utf-8"))
    payload = build_baked_payload(fixtures)
    payload_json = json.dumps(payload, indent=2, ensure_ascii=False)

    baked_count = 0
    for name in BAKED_VIEWERS:
        target = VIEWERS_DIR / name
        if target.exists():
            inject_into_viewer(target, payload_json)
            baked_count += 1
            print(f"Baked {target.name} ({len(payload['sessions'])} sessions)")
        else:
            print(f"Skipped {target.name} (not created yet)")
    print(f"Done: baked {baked_count}/{len(BAKED_VIEWERS)} viewers.")


if __name__ == "__main__":
    main()
