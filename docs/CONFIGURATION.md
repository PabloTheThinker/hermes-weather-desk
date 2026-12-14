# Configuration

Hermes Weather Desk is **config-driven**. There are no private home pins in the repo.

## Hermes Agent (primary)

```bash
hermes plugins install PabloTheThinker/hermes-weather-desk
hermes plugins enable hermes-weather-desk
hermes plugins config hermes-weather-desk
```

Set at least:

| Key | Meaning |
|-----|---------|
| `site_lat` / `site_lon` | Your site pin (required for forecast) |
| `site_label` | Short name, e.g. `Home` or `Shop` |
| `temperature_unit` | `fahrenheit` or `celsius` |
| `forecast_hours` | Default hourly window (1–48) |
| `base_url` | Optional local map/locate server |
| `locate_token` | Secret — Bearer for POST locate |
| `allow_live_coords_in_replies` | Default `false` (safer in chats) |

Settings land under your Hermes `config.yaml`:

```yaml
plugins:
  enabled:
    - hermes-weather-desk
  entries:
    hermes-weather-desk:
      site_lat: 0.0        # YOUR lat
      site_lon: 0.0        # YOUR lon
      site_label: Home
      temperature_unit: fahrenheit
      base_url: http://127.0.0.1:3215
      allow_live_coords_in_replies: false
```

Or via env (optional overrides for automation):

```bash
export WEATHER_DESK_LAT=...
export WEATHER_DESK_LON=...
```

(Env bridge can be added later; prefer `hermes plugins config`.)

## Any AI agent (HTTP / OpenAPI style)

Run the optional desk server and call the same REST/SSE surface:

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/forecast` | Prediction JSON |
| GET/POST | `/api/locate` | Consent locate |
| GET | `/api/locate/stream` | SSE live locate |
| GET | `/api/refresh` | Regenerate map |

Point Claude/Cursor/MCP wrappers at `base_url`. Auth POST locate with `Authorization: Bearer <token>`.

## Standalone YAML (server)

```bash
cp examples/config.example.yaml config.yaml
# edit lat/lon — never commit config.yaml
weatherdesk serve --config config.yaml
```

`config.yaml` is gitignored.
