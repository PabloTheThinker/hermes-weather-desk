# Storm tracks — design for Hermes Weather Desk

Brand-neutral storm awareness for **tornadoes, severe thunderstorms, and tropical cyclones**.
Radar rain is a **layer**, not the product focus. Users bring their own sites.

## How official hurricane cones work (NHC)

Public reference: [About the NHC Track Forecast Cone](https://www.nhc.noaa.gov/aboutcone.shtml).

- The **cone** (or “cone of uncertainty”) is **not** a wind-swath or a guarantee of landfall.
- At each forecast hour, NHC draws a **circle** whose radius equals the recent historical track-error statistic (roughly the circle that would have contained the center ~⅔ of the time).
- Connecting those circles (and filling the envelope) produces the familiar cone graphic.
- **Atlantic 2026** published radii (n mi): 12h=25, 24=39, 36=49, 48=62, 60=77, 72=95, 96=134, 120=200.
- **Pacific 2026** radii are smaller at longer range (see same page).
- Starting **2026**, NHC is also experimenting with **elliptical** cones (along-track vs cross-track error). Official products remain authoritative; our desk builds a **local reconstruction** from forecast points + published radii for map UX.
- Live storm list: [`CurrentStorms.json`](https://www.nhc.noaa.gov/CurrentStorms.json) (positions, intensity, advisory + KMZ links).

### What the cone is *not*

- Not a forecast of who gets wind/rain/surge.
- Hazards often extend **outside** the cone; the cone is about **center track** uncertainty.

## How severe / tornado short-range tracks work (NWS)

- Many warnings include CAP parameter **`eventMotionDescription`**:
  `time…storm…NNNDEG…NNKT…lat,lon [lat,lon…]`
- That seed is the same family of motion used by WarnGen / TIM-style **moving polygons** and SCIT-like cell tracking (15–60 min outlooks).
- Our desk parses that string → **NOW / +15 / +30 / +45 / +60** projected points (great-circle).
- Tornado **Watches** often ship with `geometry: null` — we **enrich** polygons from `affectedZones` county/zone GeoJSON.

## Our custom system (v0.2)

| Layer | Source | UX |
|-------|--------|----|
| Radar | RainViewer (z≤7 native) / Mesonet fallback | Play scrubber + local history |
| Severe track | NWS `eventMotionDescription` | Blue polyline + NOW…+60 labels |
| Tropical short track | NHC `CurrentStorms.json` motion | Amber dashed +0…+12h |
| Hurricane cone | Forecast points + NHC radii table | Circles / envelope (`tracks.build_uncertainty_cone`) |
| Alerts | api.weather.gov point queries per **user site** | Tornado / severe / tropical emphasis |
| Replay | Local `data/history/snap-*.json` | Keep hours + max MB; Play picks nearest track |

### Code map

- `src/weatherdesk/tracks.py` — motion parse, severe projection, cone radii, NHC fetch
- `src/weatherdesk/server.py` — `/api/storms`, map build, alerts enrich
- `src/weatherdesk/maphtml.py` — brand-neutral Leaflet UI
- Plugin tool `weather_storms` — names/intensity (coords only if user opts in)

### Explicitly out of scope for this layer

- Copying proprietary tracker brands
- Shipping anyone else’s home pin
- Treating rain animation as the primary “storm product”

## User config (minimum)

```yaml
sites:
  - label: Home
    lat: <yours>
    lon: <yours>
map:
  show_hurricanes: true
  show_severe_tracks: true
  show_radar: true
history:
  keep_hours: 2
  max_mb: 256
```

Hermes plugin: set `site_lat`/`site_lon` **or** `sites_json` for multi-follow.

## Honesty bar

- Local cones are **reconstructions**, not official NHC GIS.
- Always prefer linked NHC advisory / KMZ for life-safety decisions.
- Agent replies default to **no live coordinates** (`allow_live_coords_in_replies: false`).
