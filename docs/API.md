# API surface (v0)

Base URL: `http://127.0.0.1:3215` (or your Tailscale Serve URL).

## Locate

### `POST /api/locate`

```json
{
  "lat": 0.0,
  "lon": 0.0,
  "accuracy_m": 15,
  "source": "browser-watch",
  "device": "phone"
}
```

Headers (non-browser): `Authorization: Bearer <locate_token>`

### `GET /api/locate`

Latest fix or `204` if none.

### `GET /api/locate/stream`

Server-Sent Events. Each event:

```
data: {"ok":true,"lat":...,"lon":...,"accuracy_m":...,"fresh":true,...}
```

Keepalive comments: `: keepalive`

## Forecast

### `GET /api/forecast`

Open-Meteo-backed brief:

- `headline` — human one-liner
- `current` — temp / summary / wind
- `next_12h[]` — hourly temp, precip probability, weather code
- `thunderstorm_risk_12h` — bool
- `max_precip_prob_12h` — int

Anchors to fresh phone locate when available, else configured site pin.

## Map

### `GET /api/refresh`

Regenerate interactive map HTML under `data/map/`.

### `GET /api/history`

Local Play retention: `keep_hours`, `max_mb`, snapshot counts (no coordinates).

### `GET /api/storms`

Active NHC tropical cyclones from `CurrentStorms.json`.

Radar: RainViewer with `maxNativeZoom: 7` (public tiles above z7 are placeholders).
Storm track design: [STORM-TRACKS.md](STORM-TRACKS.md).
