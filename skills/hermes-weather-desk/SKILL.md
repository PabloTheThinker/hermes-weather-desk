---
name: hermes-weather-desk
description: "Use for live weather forecast, desk map, consent locate with Hermes."
version: "0.1.0"
---

# hermes-weather-desk

Hermes Weather Desk: Open-Meteo forecast tools, optional local map/locate server bridge.

## When to use

- Operator asks weather / storms / forecast near their configured site
- Check whether phone locate is fresh on the desk map
- Refresh the live weather map when the optional HTTP server is running

## Setup

```bash
hermes plugins install PabloTheThinker/hermes-weather-desk
hermes plugins enable hermes-weather-desk
hermes plugins config hermes-weather-desk
# set site_lat, site_lon, site_label for YOUR location — never share others' pins
```

## Tools

- `weather_forecast` — prediction brief (requires configured pin)
- `weather_locate_status` — consent locate freshness (coords omitted unless allowed)
- `weather_desk_status` — config + optional map server health
- `weather_desk_refresh` — regenerate map via local server
- `weather_history_status` — local Play window / disk retention

## Privacy

- No covert tracking. Locate is push + consent only.
- Default: do not echo live lat/lon into chat (`allow_live_coords_in_replies: false`).
- Never commit real home addresses or live coordinates into the plugin repo.

## Pitfalls

- Forecast refuses 0,0 — users must configure their own pin
- Optional map server is separate (`weatherdesk serve` / house install); tools still work for forecast alone
- RainViewer public tiles hard-stop ~z7 if you fork the map UI
