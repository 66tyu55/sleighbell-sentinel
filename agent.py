#!/usr/bin/env python3
"""Sleighbell Sentinel — a personal deadline & allowance watchdog agent.

Built for Fly.io Hack-mas 2026. Runs on a Sprite; uses the Sprites
OpenRouter *managed connector* through the gateway so no API key ever
lives on the Sprite. Falls back to a deterministic offline briefing
when the connector is not configured, so the demo always works.

The agent watches a personal inventory of expiring things — free-tier
credits, trial windows, bounty deadlines, check-in streaks — and turns
it into one ranked action list: eat it today, watch it, or let it go.
Sample data is fictional; point it at your own inventory JSON.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

GATEWAY_CANDIDATES = [
    "http://sprite.internal/v1/gateway",          # Sprites 2
    "https://api.sprites.dev/v1/gateway",          # Sprites 1
]


def parse_ts(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def classify(item, now):
    """Return (bucket, hours_left) for one inventory item."""
    expiry = parse_ts(item.get("expires_at"))
    reset = parse_ts(item.get("resets_at"))
    target = min([t for t in (expiry, reset) if t], default=None)
    if target is None:
        return "watch", None
    hours = (target - now).total_seconds() / 3600
    if hours < 0:
        return "expired", hours
    if hours <= 24:
        return "today", hours
    if hours <= 24 * 7:
        return "week", hours
    return "watch", hours


def briefing(inventory, now=None):
    now = now or datetime.now(timezone.utc)
    buckets = {"today": [], "week": [], "watch": [], "expired": []}
    for item in inventory.get("items", []):
        bucket, hours = classify(item, now)
        entry = dict(item, hours_left=None if hours is None else round(hours, 1))
        buckets[bucket].append(entry)
    for entries in buckets.values():
        entries.sort(key=lambda e: (e["hours_left"] is None, e["hours_left"]))
    value_at_risk = sum(
        e.get("value_usd", 0) for e in buckets["today"] + buckets["week"]
    )
    return {
        "generated_at": now.isoformat(),
        "owner": inventory.get("owner", "demo"),
        "value_at_risk_usd": round(value_at_risk, 2),
        "buckets": buckets,
        "headline": headline(buckets, value_at_risk),
    }


def headline(buckets, value_at_risk):
    today = len(buckets["today"])
    if today:
        return (f"{today} thing(s) expire within 24h — "
                f"${value_at_risk:.2f} of value at risk this week. Eat today first.")
    if buckets["week"]:
        return f"Nothing due today; {len(buckets['week'])} item(s) land this week."
    return "All quiet. Nothing expiring soon — go build something."


def discover_connector(provider="openrouter"):
    """Ask the Sprites gateway which connectors this Sprite may use.

    Returns the gateway_base_url for `provider`, or None when not on a
    Sprite / connector not granted. The Sprite never sees a raw token.
    """
    override = os.environ.get("CONNECTOR_GATEWAY_BASE")
    bases = [override] if override else GATEWAY_CANDIDATES
    for base in bases:
        if not base:
            continue
        try:
            with urllib.request.urlopen(f"{base}/list", timeout=3) as resp:
                data = json.loads(resp.read())
        except Exception:
            continue
        for conn in data.get("connections", []):
            if conn.get("provider") == provider:
                return conn.get("gateway_base_url") or (
                    f"{base}/{provider}/{conn.get('id')}")
    return None


def llm_summary(report):
    """Summarize via the OpenRouter managed connector, if reachable."""
    base = discover_connector("openrouter")
    if not base:
        return None
    payload = json.dumps({
        "model": os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
        "messages": [
            {"role": "system",
             "content": "You are Sleighbell Sentinel, a terse personal "
                        "watchdog. Rank actions, name deadlines, no fluff."},
            {"role": "user",
             "content": "Brief me on this inventory report:\n"
                        + json.dumps(report, indent=2)},
        ],
    }).encode()
    req = urllib.request.Request(
        f"{base}/chat/completions", data=payload,
        headers={"Content-Type": "application/json"})  # no Authorization: gateway injects it
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"]
    except Exception as exc:  # demo must never hard-fail on the model call
        return f"(connector summary unavailable: {exc})"


def render_text(report):
    lines = [f"🔔 Sleighbell Sentinel — {report['headline']}",
             f"Value at risk this week: ${report['value_at_risk_usd']:.2f}", ""]
    icons = {"today": "🔴 TODAY", "week": "🟡 THIS WEEK",
             "watch": "🟢 WATCHING", "expired": "⚫ EXPIRED"}
    for bucket in ("today", "week", "watch", "expired"):
        entries = report["buckets"][bucket]
        if not entries:
            continue
        lines.append(icons[bucket])
        for e in entries:
            when = ("no deadline" if e["hours_left"] is None
                    else f"{e['hours_left']}h left")
            lines.append(f"  - {e['name']}: {e.get('action','')} ({when})")
        lines.append("")
    return "\n".join(lines)


def main(argv):
    path = argv[1] if len(argv) > 1 else os.path.join(
        os.path.dirname(__file__), "inventory.sample.json")
    with open(path) as fh:
        inventory = json.load(fh)
    report = briefing(inventory)
    print(render_text(report))
    summary = llm_summary(report)
    if summary:
        print("— connector summary (OpenRouter via Sprites gateway) —")
        print(summary)
    else:
        print("(offline mode: no Sprites connector reachable; "
              "deterministic briefing above)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
