# Replay history

Hermes Weather Desk can keep a **local** history of radar frames + storm track vectors so **Play** can scrub the last 30 minutes / 1 hour / 2 hours (user-configurable).

## What is stored

Under your data directory (default `./data/history/` next to `config.yaml`):

- Lightweight `snap-<unix>.json` files: radar frame list, track vectors, alert *names* (not street addresses)
- Optional still images if you enable `history.save_stills` (uses more disk)

**Nothing is uploaded.** Retention is entirely on the user's machine.

## Config

```yaml
history:
  enabled: true
  keep_hours: 2          # Play window — 0.5 / 1 / 2 / …
  max_mb: 256            # hard disk cap; oldest snaps pruned first
  save_stills: false     # set true only if you have spare disk
```

Also via Hermes plugin config:

| Key | Default | Meaning |
|-----|---------|---------|
| `history_keep_hours` | `2` | Replay window |
| `history_max_mb` | `256` | Disk budget |

## Play behaviour

1. Radar scrubber walks RainViewer (or Mesonet) frames in the kept window.
2. Track scrubber / Play picks the nearest saved track vector for that frame time.
3. When disk or age limits hit, oldest snapshots are deleted automatically.

## Privacy

- Do not commit `data/` or `history/` — both are gitignored.
- Default tools omit live lat/lon from chat (`allow_live_coords_in_replies: false`).
- Public repo ships **empty** history; every install starts clean.
