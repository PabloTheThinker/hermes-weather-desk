# Hermes Weather Desk

Live weather **forecast**, optional **consent locate**, optional **map server**, and **local Play/replay history** for [Hermes Agent](https://hermes-agent.nousresearch.com/docs) — also usable by any agent over HTTP.

Brand-neutral. **No vendor chrome. No private home data in this repo.** You configure your own site pin.

## Install (Hermes plugin)

```bash
hermes plugins install PabloTheThinker/hermes-weather-desk
hermes plugins enable hermes-weather-desk
hermes plugins config hermes-weather-desk   # set YOUR site_lat / site_lon
```

Local/dev:

```bash
ln -s "$(pwd)" "$HERMES_HOME/plugins/hermes-weather-desk"
hermes plugins enable hermes-weather-desk
hermes plugins doctor hermes-weather-desk
```

## What the agent gets

| Tool | Job |
|------|-----|
| `weather_forecast` | Open-Meteo prediction (headline, precip odds, storm risk) |
| `weather_locate_status` | Consent locate freshness from optional local server |
| `weather_desk_status` | Config + map-server health |
| `weather_desk_refresh` | Regenerate live map via local server |
| `weather_history_status` | Local Play window: snapshot count / retention (no coords) |

Bundled skill under `skills/hermes-weather-desk/`.

## Play / history (your disk)

**Play** scrubs the last **30 min → 2 h** (configurable) of radar + the nearest saved storm track.

- Stored only under your `data/history/` (gitignored)
- Cap with `history_keep_hours` + `history_max_mb` so disk stays bounded
- Fresh installs start empty — nothing from other users

Details: [docs/HISTORY.md](docs/HISTORY.md)

## Configuration

See [docs/CONFIGURATION.md](docs/CONFIGURATION.md). Forecast **refuses** the default `0,0` pin — every user must set their own coordinates.

## Optional local map / locate server

Forecast tools work **without** a local server. For the interactive map + GPS push + SSE:

```bash
pip install -e .
cp examples/config.example.yaml config.yaml   # your lat/lon only
weatherdesk serve --config config.yaml        # http://127.0.0.1:3215/
```

Prefer localhost + Tailscale Serve (not a public Funnel) for locate.

HTTP API: [docs/API.md](docs/API.md) · Privacy checklist: [docs/PRIVACY.md](docs/PRIVACY.md)

## Privacy

- Locate is **opt-in** push (browser / Shortcut / OwnTracks).
- Default: tools **omit live lat/lon** from chat replies.
- Never commit `config.yaml`, `data/`, tokens, or real addresses.
- This repository is scrubbed of personal pins and house branding.

## Layout

```
plugin.yaml          # Hermes manifest + config_schema
__init__.py          # register(ctx)
schemas.py / tools.py
skills/hermes-weather-desk/
docs/ CONFIGURATION · HISTORY · PRIVACY · API
examples/config.example.yaml
src/weatherdesk/     # CLI + history module
```

## Validate

```bash
hermes plugins validate .
hermes plugins doctor .
```

## License

MIT
