# Hermes Weather Desk — privacy & public-release checklist

Last scrub: 2026-12-14

## Must be true before `gh repo edit --visibility public`

- [x] No house street address
- [x] No Spring Hill / Hernando / personal ZIP as product defaults
- [x] No live lat/lon defaults (placeholders are `0.0`)
- [x] No Tailscale host / Funnel URLs
- [x] No Vektra gold / house brand tokens as product chrome
- [x] No `~/.ilo`, secrets paths, or other agents' keys
- [x] `config.yaml` / `data/` / `history/` gitignored
- [x] Locate token is `secret` type in `config_schema`
- [x] Tools default `allow_live_coords_in_replies: false`
- [x] LICENSE author attribution (`PabloTheThinker`) only — not personal PII

## User-owned data (never ship)

| Path | Contents |
|------|----------|
| `config.yaml` | Their site pin |
| `data/history/` | Replay snapshots |
| env / Hermes plugin config | `site_lat` / `site_lon` / tokens |

## Replay history (public design)

- Snapshots are **local-only**
- Retention: `history_keep_hours` (default 2) + `history_max_mb` (default 256)
- Play scrubs radar frames + nearest saved track in that window
- Empty on fresh install

## Rating (pre-public)

| Area | Score | Note |
|------|-------|------|
| Privacy scrub | **9/10** | Clean of house markers; keep scanning before each release |
| Hermes plugin surface | **8/10** | validate/doctor pass; forecast tools solid |
| Config system | **8/10** | config_schema + docs; env overrides still thin |
| Replay history | **7/10** | Design + module shipped; full map server still scaffolding |
| Map server package | **4/10** | CLI stub — house scripts not yet fully ported |
| Docs for community | **7/10** | README / CONFIGURATION / HISTORY / API |

**Overall public-ready for plugin forecast + config: yes.**  
**Overall “complete zoom.earth desk” product: not yet** — finish `weatherdesk serve` port before calling it feature-complete.

Making the GitHub repo **public** still needs Pablo’s seal (`gh repo edit --visibility public`).
