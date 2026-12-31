# 🔔 Sleighbell Sentinel

A personal deadline & allowance watchdog agent, built during
[Fly.io Hack-mas 2026](https://fly.io/hackmas). It lives on a Sprite,
watches everything in your life that expires — free-tier credits,
trial windows, bounty deadlines, check-in streaks — and gives you one
ranked briefing: **eat today, this week, or let it go**, with the
dollar value at risk.

## Why a Sprite + connector

- The agent runs on a hardware-isolated Sprite that sleeps when idle
  and wakes remembering its inventory.
- Model summaries go through the **Sprites OpenRouter managed
  connector**: the gateway injects the credential, so **no API key
  ever lives on the Sprite**. A prompt-injected agent cannot leak a
  key it never held.
- No connector reachable? It degrades to a deterministic offline
  briefing instead of failing.

## Run it

```bash
python3 agent.py                 # CLI briefing (sample inventory)
python3 agent.py my-inventory.json
PORT=8080 python3 server.py      # web demo; /api/briefing for JSON
```

Inventory format: see `inventory.sample.json` (fictional demo data —
point it at your own).

## Deploy on a Sprite

1. Sign up at fly.io (Free plan; $1 welcome credit, no card to start).
2. Dashboard → your org → **Connectors** → enable the **OpenRouter
   managed connector** (one click), grant access to your Sprite
   (label or name prefix).
3. Create a Sprite, clone this repo into it, run `python3 server.py`.
   The Sprite's HTTPS URL is your live demo.
4. Inside the Sprite, `sprite-env connectors find openrouter`
   (Sprites 2) shows the gateway URL; `agent.py` also auto-discovers
   it via the gateway `/list` endpoint. Override with
   `CONNECTOR_GATEWAY_BASE` if needed.

## Tests

```bash
python3 -m pytest tests -q
```

MIT licensed. Built with an AI coding agent during Hack-mas,
Dec 31 2026.
