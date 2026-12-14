"""Local replay history for radar + storm tracks.

Stores lightweight JSON snapshots under a user-owned data dir.
Retention is driven by config (hours + max disk MB) — never ships
with anyone else's pins or coordinates.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


DEFAULT_HOURS = 2
DEFAULT_MAX_MB = 256


def history_dir(root: Path) -> Path:
    d = Path(root) / "history"
    d.mkdir(parents=True, exist_ok=True)
    return d


def append_snapshot(
    root: Path,
    *,
    radar_frames: list[dict] | None = None,
    tracks: list[dict] | None = None,
    alerts_summary: list[dict] | None = None,
    meta: dict | None = None,
) -> Path:
    """Append one time-stamped snapshot. Coords only if the user put them in tracks."""
    ts = int(time.time())
    path = history_dir(root) / f"snap-{ts}.json"
    payload = {
        "ts": ts,
        "radar_frames": radar_frames or [],
        "tracks": tracks or [],
        "alerts_summary": alerts_summary or [],
        "meta": meta or {},
    }
    path.write_text(json.dumps(payload, separators=(",", ":")))
    return path


def list_snapshots(root: Path, since_ts: int | None = None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for p in sorted(history_dir(root).glob("snap-*.json")):
        try:
            data = json.loads(p.read_text())
        except Exception:
            continue
        if since_ts is not None and int(data.get("ts") or 0) < since_ts:
            continue
        data["_path"] = str(p)
        out.append(data)
    return out


def prune(
    root: Path,
    *,
    keep_hours: float = DEFAULT_HOURS,
    max_mb: float = DEFAULT_MAX_MB,
) -> dict[str, int]:
    """Drop snapshots older than keep_hours, then trim by size if still over max_mb."""
    d = history_dir(root)
    files = sorted(d.glob("snap-*.json"), key=lambda p: p.stat().st_mtime)
    cutoff = time.time() - keep_hours * 3600
    removed = 0
    for p in files:
        if p.stat().st_mtime < cutoff:
            p.unlink(missing_ok=True)
            removed += 1
    files = sorted(d.glob("snap-*.json"), key=lambda p: p.stat().st_mtime)
    total = sum(p.stat().st_size for p in files)
    cap = int(max_mb * 1024 * 1024)
    while files and total > cap:
        victim = files.pop(0)
        total -= victim.stat().st_size
        victim.unlink(missing_ok=True)
        removed += 1
    return {"removed": removed, "kept": len(files), "bytes": total}


def window_for_play(root: Path, hours: float = DEFAULT_HOURS) -> list[dict[str, Any]]:
    since = int(time.time() - hours * 3600)
    return list_snapshots(root, since_ts=since)
