# Configuration

Hermes Weather Desk is **config-driven**. There are no private home pins in the repo.
You only need: **your location(s)** (+ optional places to follow).

## Hermes Agent (primary)

```bash
hermes plugins install PabloTheThinker/hermes-weather-desk
hermes plugins enable hermes-weather-desk
hermes plugins config hermes-weather-desk
```

| Key | Meaning |
|-----|---------|
| `site_lat` / `site_lon` | Primary pin (required unless `sites_json`) |
| `site_label` | Short name |
| `sites_json` | Optional JSON array of all sites to follow |
| `temperature_unit` | `fahrenheit` or `celsius` |
| `forecast_hours` | Hourly window (1–48) |
| `base_url` | Local map/locate/storms server |
| `locate_token` | Secret Bearer for POST locate |
| `allow_live_coords_in_replies` | Default `false` |
| `history_keep_hours` / `history_max_mb` | Local Play retention |

```yaml
plugins:
  enabled:
    - hermes-weather-desk
  entries:
    hermes-weather-desk:
      site_lat: 0.0
      site_lon: 0.0
      site_label: Home
      # sites_json: '[{"label":"Home","lat":0,"lon":0},{"label":"Work","lat":0,"lon":0}]'
      temperature_unit: fahrenheit
      base_url: http://127.0.0.1:3215
      allow_live_coords_in_replies: false
      history_keep_hours: 2
      history_max_mb: 256
```

Env overrides (server / automation):

```bash
export WEATHER_DESK_LAT=...
export WEATHER_DESK_LON=...
export WEATHER_DESK_LABEL=Home
export WEATHER_DESK_LOCATE_TOKEN=...
```

## Standalone YAML (map server)

```bash
cp examples/config.example.yaml config.yaml
# edit sites — never commit config.yaml
weatherdesk serve --config config.yaml
```

Key blocks: `sites`, `server`, `map`, `forecast`, `privacy`, `history`.

## HTTP surface (any agent)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Interactive map |
| GET | `/api/forecast` | Prediction JSON |
| GET/POST | `/api/locate` | Consent locate |
| GET | `/api/locate/stream` | SSE live locate |
| GET | `/api/refresh` | Regenerate map |
| GET | `/api/history` | Replay retention stats |
| GET | `/api/storms` | Active NHC storms |

Auth POST locate with `Authorization: Bearer <token>`.
