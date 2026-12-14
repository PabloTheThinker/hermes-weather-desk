# Hermes Weather Desk

Live **forecast**, multi-site pins, optional **consent locate**, full **map server** (radar Play/replay), and **storm tracks** (severe/tornado + NHC tropical) for [Hermes Agent](https://hermes-agent.nousresearch.com/docs) — also usable by any agent over HTTP.

Brand-neutral. **No vendor chrome. No private home data in this repo.** You configure your own locations.

## Install (Hermes plugin)

```bash
hermes plugins install PabloTheThinker/hermes-weather-desk
hermes plugins enable hermes-weather-desk
hermes plugins config hermes-weather-desk   # set YOUR site_lat / site_lon (or sites_json)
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
| `weather_forecast` | Open-Meteo prediction for your primary site |
| `weather_locate_status` | Consent locate freshness (coords off by default) |
| `weather_desk_status` | Config + map-server health |
| `weather_desk_refresh` | Regenerate live map via local server |
| `weather_history_status` | Local Play window / retention (no coords) |
| `weather_storms` | Active NHC tropical cyclones |

Bundled skill under `skills/hermes-weather-desk/`.

## Map server (full port)

```bash
pip install -e .
cp examples/config.example.yaml config.yaml   # YOUR sites only
weatherdesk serve --config config.yaml        # http://127.0.0.1:3215/
weatherdesk refresh --config config.yaml
weatherdesk history --config config.yaml
```

Includes multi-site pins, RainViewer/Mesonet radar + Play, local replay history, NWS severe/tornado tracks + zone enrich, NHC storms + short tropical motion, and APIs: forecast / locate / SSE / refresh / history / storms.

Prefer **localhost + Tailscale Serve** (not a public Funnel) for locate.

## Play / history

**Play** scrubs the last **30 min → 2 h** (configurable) of radar + nearest saved storm track.

- Stored only under your `data/history/` (gitignored)
- Cap with `history.keep_hours` + `history.max_mb`
- Fresh installs start empty

Details: [docs/HISTORY.md](docs/HISTORY.md) · Storm design: [docs/STORM-TRACKS.md](docs/STORM-TRACKS.md)

## Configuration

See [docs/CONFIGURATION.md](docs/CONFIGURATION.md). Forecast **refuses** `0,0` — set your own pin(s).

Multi-site YAML:

```yaml
sites:
  - label: Home
    lat: 0.0
    lon: 0.0
  - label: Work
    lat: 0.0
    lon: 0.0
```

Hermes: `site_lat`/`site_lon` **or** `sites_json` JSON array.

## Privacy

- Locate is **opt-in** push.
- Default: tools **omit live lat/lon** from chat replies.
- Never commit `config.yaml`, `data/`, tokens, or real addresses.

HTTP API: [docs/API.md](docs/API.md) · Checklist: [docs/PRIVACY.md](docs/PRIVACY.md)

## Layout

```
plugin.yaml · __init__.py · schemas.py · tools.py
skills/hermes-weather-desk/
docs/  CONFIGURATION · API · HISTORY · PRIVACY · STORM-TRACKS
examples/config.example.yaml
src/weatherdesk/  config · tracks · history · maphtml · server · cli
```

## Validate

```bash
hermes plugins validate .
hermes plugins doctor .
```

## License

MIT
