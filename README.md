# hermes-envdesk

**Environment Desk for Hermes Agent** — live weather map, consent location push, and short-range forecast for any operator.

Brand-neutral. No vendor chrome. Works with [Hermes Agent](https://hermes-agent.nousresearch.com/docs).

## What it is

| Piece | Job |
|-------|-----|
| **Map UI** | Satellite + radar + NWS alerts + storm track projections (mobile-first) |
| **Locate API** | Consent GPS push from phone (browser / Shortcut / OwnTracks) + SSE live updates |
| **Forecast API** | Open-Meteo 12h prediction brief (precip odds, thunderstorm risk) |
| **Hermes skill** | Agent runbook: refresh map, read forecast, page human on severe |

House-private installs (custom colors, home secrets, Tailscale Serve) are **out of tree** — see your own vault. This repo ships defaults only.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp examples/config.example.yaml config.yaml   # set lat/lon for YOUR site
envdesk serve --config config.yaml           # http://127.0.0.1:3215/
```

Open the URL on your phone (same LAN or Tailscale). Tap **◎** to share GPS (browser prompt).

## HTTP API

| Method | Path | Notes |
|--------|------|-------|
| GET | `/` | → live map |
| GET/POST | `/api/locate` | latest fix / push fix (`lat`,`lon`, optional `accuracy_m`,`source`,`device`) |
| GET | `/api/locate/stream` | **SSE** — `data: {json}` on each push |
| POST | `/api/owntracks` | OwnTracks HTTP compatible |
| GET | `/api/forecast` | Open-Meteo prediction JSON |
| GET | `/api/refresh` | regenerate map artifacts |

Auth for POST: `Authorization: Bearer <token>` (see `config.yaml`). Browser same-origin posts allowed when enabled.

## Hermes skill

Copy `skill/hermes-envdesk/` into your Hermes skills tree (or `hermes skills install` when published).

```text
Use when: weather, radar, tornado/track, local forecast, phone locate on the desk map.
```

## Privacy

- Location is **opt-in** (user grants GPS).
- Do not bind this to the public internet without auth; prefer localhost + Tailscale Serve (not Funnel) or a reverse proxy with TLS + token.
- Never commit real home addresses or live coordinates.

## Status

v0 — extracted from a private Environment Desk build; public remake in progress.

## License

MIT
