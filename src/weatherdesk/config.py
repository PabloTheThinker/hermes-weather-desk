"""Load user config for Hermes Weather Desk — never ships private pins."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    "server": {"host": "127.0.0.1", "port": 3215, "locate_token": ""},
    "sites": [{"label": "Home", "lat": 0.0, "lon": 0.0}],
    "map": {
        "theme": "neutral",
        "basemap": "satellite",
        "rainviewer_max_native_zoom": 7,
        "show_hurricanes": True,
        "show_severe_tracks": True,
        "show_radar": True,
    },
    "forecast": {
        "provider": "open-meteo",
        "hours": 12,
        "temperature_unit": "fahrenheit",
        "wind_unit": "mph",
    },
    "privacy": {
        "allow_browser_locate": True,
        "store_locate": True,
        "allow_live_coords_in_replies": False,
    },
    "history": {
        "enabled": True,
        "keep_hours": 2.0,
        "max_mb": 256.0,
        "save_stills": False,
    },
}


def _deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    cfg = copy.deepcopy(DEFAULTS)
    path = Path(path or os.environ.get("WEATHERDESK_CONFIG") or "config.yaml")
    loaded: dict = {}
    if path.is_file():
        text = path.read_text()
        try:
            import yaml  # type: ignore

            loaded = yaml.safe_load(text) or {}
        except Exception:
            loaded = json.loads(text) if text.strip().startswith("{") else {}
        if not isinstance(loaded, dict):
            loaded = {}
        cfg = _deep_merge(cfg, loaded)
    # Legacy single `site:` → sites list
    if isinstance(loaded.get("site"), dict) and not loaded.get("sites"):
        s = loaded["site"]
        cfg["sites"] = [
            {
                "label": s.get("label") or "Home",
                "lat": float(s.get("lat") or 0),
                "lon": float(s.get("lon") or 0),
            }
        ]
    # Env overrides for automation
    if os.environ.get("WEATHER_DESK_LAT") and os.environ.get("WEATHER_DESK_LON"):
        cfg["sites"] = [
            {
                "label": os.environ.get("WEATHER_DESK_LABEL") or "Home",
                "lat": float(os.environ["WEATHER_DESK_LAT"]),
                "lon": float(os.environ["WEATHER_DESK_LON"]),
            }
        ]
    tok = os.environ.get("WEATHER_DESK_LOCATE_TOKEN")
    if tok:
        cfg.setdefault("server", {})["locate_token"] = tok
    return cfg


def primary_site(cfg: dict) -> dict:
    sites = cfg.get("sites") or []
    for s in sites:
        try:
            if float(s.get("lat") or 0) != 0.0 or float(s.get("lon") or 0) != 0.0:
                return dict(s)
        except (TypeError, ValueError):
            continue
    return {"label": "Home", "lat": 0.0, "lon": 0.0}


def sites_configured(cfg: dict) -> list[dict]:
    out = []
    for s in cfg.get("sites") or []:
        try:
            lat, lon = float(s.get("lat") or 0), float(s.get("lon") or 0)
        except (TypeError, ValueError):
            continue
        if lat == 0.0 and lon == 0.0:
            continue
        out.append({"label": str(s.get("label") or "Site"), "lat": lat, "lon": lon})
    return out


def data_root(cfg: dict, config_path: Path | None = None) -> Path:
    raw = (cfg.get("data_dir") if isinstance(cfg, dict) else None) or "data"
    p = Path(raw)
    if not p.is_absolute() and config_path is not None:
        p = (config_path.parent / p).resolve()
    elif not p.is_absolute():
        p = Path.cwd() / p
    p.mkdir(parents=True, exist_ok=True)
    return p
