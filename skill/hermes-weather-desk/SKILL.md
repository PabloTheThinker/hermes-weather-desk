name: hermes-weather-desk
description: "Use for live weather map, forecast, consent locate with Hermes."
version: "0.1.0"
---

# hermes-weather-desk

Live Environment Desk for Hermes: radar/alerts/tracks map, Open-Meteo forecast, consent GPS locate.

## When to use

- Operator asks weather / storms / radar / forecast near a configured site
- Phone locate on the desk map (consent)
- "Refresh the weather map" / severe briefing

## Procedure

1. Ensure `weatherdesk serve` is running (or start it): `weatherdesk serve --config config.yaml`
2. Forecast: `GET /api/forecast` — lead with `headline`, then next hours
3. Live map: open the configured base URL; regenerate with `GET /api/refresh` or `envdesk refresh`
4. Locate: only with operator consent — never invent coordinates; read `GET /api/locate`
5. Severe: prefer official NWS alert text; map polygons are situational aids

## Privacy

- No covert tracking. Locate is push + consent only.
- Do not paste live lat/lon into public chats.
- Config holds site lat/lon — treat as private.

## Pitfalls

- RainViewer public radar tiles hard-stop around zoom 7 — use `maxNativeZoom: 7` or Mesonet for close-ups
- Prefer IPv4 if RainViewer AAAA fails
- Mobile-first UI: layers in a sheet; do not stack desktop panels on phones
