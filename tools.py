"""Hermes Weather Desk tool handlers — no house secrets, config-driven."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

_ctx = None

WMO = {
    0: "Clear",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Snow",
    75: "Heavy snow",
    80: "Rain showers",
    81: "Rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm + hail",
    99: "Thunderstorm + heavy hail",
}


def _sites_from_cfg(cfg: dict) -> list[dict]:
    raw = (cfg.get("sites_json") or "").strip()
    if raw:
        try:
            arr = json.loads(raw)
            out = []
            for s in arr:
                lat, lon = float(s.get("lat") or 0), float(s.get("lon") or 0)
                if lat == 0.0 and lon == 0.0:
                    continue
                out.append({"label": str(s.get("label") or "Site"), "lat": lat, "lon": lon})
            if out:
                return out
        except Exception:
            pass
    lat, lon = cfg.get("site_lat"), cfg.get("site_lon")
    try:
        lat_f, lon_f = float(lat or 0), float(lon or 0)
    except (TypeError, ValueError):
        return []
    if lat_f == 0.0 and lon_f == 0.0:
        return []
    return [{"label": str(cfg.get("site_label") or "Home"), "lat": lat_f, "lon": lon_f}]


def bind_ctx(ctx) -> None:
    global _ctx
    _ctx = ctx


def _cfg() -> dict:
    if _ctx is None:
        return {}
    try:
        if hasattr(_ctx, "get_config"):
            return dict(_ctx.get_config() or {})
    except Exception:
        pass
    return {}


def _ok(data: Any) -> str:
    return json.dumps({"success": True, "data": data}, ensure_ascii=False, default=str)


def _err(msg: str) -> str:
    return json.dumps({"success": False, "error": msg}, ensure_ascii=False)


def _http_json(url: str, timeout: float = 30) -> tuple[int, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "HermesWeatherDesk/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", errors="replace")
            if not body:
                return r.status, None
            return r.status, json.loads(body)
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:
        raise RuntimeError(str(e)) from e


def _http_text(url: str, timeout: float = 120) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "HermesWeatherDesk/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except Exception as e:
        raise RuntimeError(str(e)) from e


def handle_forecast(params: dict, **kwargs) -> str:
    del kwargs
    cfg = _cfg()
    lat = params.get("lat")
    lon = params.get("lon")
    label = str(cfg.get("site_label") or "Home")
    if lat is None or lon is None:
        sites = _sites_from_cfg(cfg)
        if not sites:
            return _err(
                "Configure sites via: hermes plugins config hermes-weather-desk "
                "(site_lat/site_lon or sites_json)"
            )
        lat, lon, label = sites[0]["lat"], sites[0]["lon"], sites[0]["label"]
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return _err("Configure site_lat/site_lon or sites_json first")
    if lat_f == 0.0 and lon_f == 0.0:
        return _err("site still at 0,0 — set your own pin(s) first")

    hours = int(params.get("hours") or cfg.get("forecast_hours") or 12)
    hours = max(1, min(48, hours))
    temp_unit = str(cfg.get("temperature_unit") or "fahrenheit")
    wind_unit = str(cfg.get("wind_unit") or "mph")
    precip_unit = "inch" if temp_unit == "fahrenheit" else "mm"

    q = urllib.parse.urlencode(
        {
            "latitude": lat_f,
            "longitude": lon_f,
            "current": "temperature_2m,weather_code,wind_speed_10m,wind_direction_10m,precipitation",
            "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code,wind_speed_10m",
            "forecast_days": 2 if hours <= 48 else 3,
            "timezone": "auto",
            "wind_speed_unit": wind_unit,
            "temperature_unit": temp_unit,
            "precipitation_unit": precip_unit,
        }
    )
    try:
        status, raw = _http_json(f"https://api.open-meteo.com/v1/forecast?{q}")
    except Exception as e:
        return _err(f"open-meteo fetch failed: {e}")
    if status != 200 or not isinstance(raw, dict):
        return _err(f"open-meteo HTTP {status}")

    cur = raw.get("current") or {}
    hourly = raw.get("hourly") or {}
    times = hourly.get("time") or []
    now_local = cur.get("time")
    start = times.index(now_local) if now_local in times else 0
    out_hours = []
    for i in range(start, min(start + hours, len(times))):
        code = (hourly.get("weather_code") or [None])[i]
        try:
            code_i = int(code) if code is not None else None
        except (TypeError, ValueError):
            code_i = None
        try:
            prob_i = int((hourly.get("precipitation_probability") or [None])[i] or 0)
        except (TypeError, ValueError):
            prob_i = 0
        out_hours.append(
            {
                "time": times[i],
                "temp": (hourly.get("temperature_2m") or [None])[i],
                "precip_prob": prob_i,
                "precip": (hourly.get("precipitation") or [None])[i],
                "wind": (hourly.get("wind_speed_10m") or [None])[i],
                "weather_code": code_i,
                "summary": WMO.get(code_i, f"code {code}"),
            }
        )
    max_prob = max((int(h["precip_prob"] or 0) for h in out_hours), default=0)
    stormy = any(int(h["weather_code"] or 0) >= 95 for h in out_hours)
    if stormy:
        headline = f"Thunderstorm risk in the next {hours} hours"
    elif max_prob >= 70:
        headline = f"High rain chance (up to {max_prob}%) next {hours}h"
    elif max_prob >= 40:
        headline = f"Rain possible (up to {max_prob}%) next {hours}h"
    else:
        headline = f"Quieter stretch — low precip odds next {hours}h"

    allow_coords = bool(cfg.get("allow_live_coords_in_replies"))
    payload = {
        "provider": "open-meteo",
        "site_label": label,
        "headline": headline,
        "temperature_unit": temp_unit,
        "wind_unit": wind_unit,
        "current": {
            "temp": cur.get("temperature_2m"),
            "summary": WMO.get(cur.get("weather_code"), "—"),
            "weather_code": cur.get("weather_code"),
            "wind": cur.get("wind_speed_10m"),
            "precip": cur.get("precipitation"),
            "time": cur.get("time"),
        },
        "max_precip_prob": max_prob,
        "thunderstorm_risk": stormy,
        "hourly": out_hours,
    }
    if allow_coords:
        payload["site"] = {"lat": lat_f, "lon": lon_f}
    return _ok(payload)


def handle_locate_status(params: dict, **kwargs) -> str:
    del params, kwargs
    cfg = _cfg()
    base = str(cfg.get("base_url") or "http://127.0.0.1:3215").rstrip("/")
    try:
        status, data = _http_json(f"{base}/api/locate", timeout=10)
    except Exception as e:
        return _err(f"locate unreachable at {base}: {e}")
    if status == 204:
        return _ok({"present": False, "message": "No locate fix stored yet"})
    if status != 200 or not isinstance(data, dict):
        return _err(f"locate HTTP {status}")
    allow = bool(cfg.get("allow_live_coords_in_replies"))
    out = {
        "present": True,
        "fresh": data.get("fresh"),
        "age_s": data.get("age_s"),
        "accuracy_m": data.get("accuracy_m"),
        "source": data.get("source"),
        "device": data.get("device"),
        "ts": data.get("ts"),
    }
    if allow:
        out["lat"] = data.get("lat")
        out["lon"] = data.get("lon")
    else:
        out["coords"] = "omitted (allow_live_coords_in_replies=false)"
    return _ok(out)


def handle_desk_status(params: dict, **kwargs) -> str:
    del params, kwargs
    cfg = _cfg()
    base = str(cfg.get("base_url") or "http://127.0.0.1:3215").rstrip("/")
    label = str(cfg.get("site_label") or "Home")
    lat = cfg.get("site_lat")
    lon = cfg.get("site_lon")
    configured = not (float(lat or 0) == 0.0 and float(lon or 0) == 0.0)
    server_ok = False
    detail = None
    try:
        status, _ = _http_text(f"{base}/weather-live.html", timeout=5)
        server_ok = status == 200
        detail = f"HTTP {status}"
    except Exception as e:
        detail = str(e)
    out = {
        "site_label": label,
        "site_configured": configured,
        "base_url": base,
        "map_server_reachable": server_ok,
        "map_server_detail": detail,
        "hint": None
        if configured
        else "Run: hermes plugins config hermes-weather-desk  (set site_lat / site_lon)",
    }
    return _ok(out)


def handle_desk_refresh(params: dict, **kwargs) -> str:
    del params, kwargs
    cfg = _cfg()
    base = str(cfg.get("base_url") or "http://127.0.0.1:3215").rstrip("/")
    try:
        status, text = _http_text(f"{base}/api/refresh", timeout=180)
    except Exception as e:
        return _err(f"refresh failed — is weatherdesk serve running at {base}? {e}")
    return _ok({"http_status": status, "output_tail": (text or "")[-800:]})


def handle_history_status(params: dict, **kwargs) -> str:
    """Local replay history stats — no coordinate dump."""
    del kwargs
    cfg = _cfg()
    hours = float(params.get("hours") or cfg.get("history_keep_hours") or 2.0)
    max_mb = float(cfg.get("history_max_mb") or 256.0)
    # Prefer optional local data dir next to plugin, else cwd/data
    from pathlib import Path

    roots = [
        Path.cwd() / "data",
        Path(__file__).resolve().parent / "data",
    ]
    root = next((r for r in roots if (r / "history").is_dir()), roots[0])
    try:
        from weatherdesk.history import list_snapshots, prune, window_for_play
    except Exception:
        # Plugin drop-in may not have package on path — soft report
        hist = root / "history"
        snaps = sorted(hist.glob("snap-*.json")) if hist.is_dir() else []
        return _ok(
            {
                "enabled": True,
                "keep_hours": hours,
                "max_mb": max_mb,
                "data_root": str(root),
                "snapshots": len(snaps),
                "note": "history module not importable in this process; counted files only",
            }
        )
    prune(root, keep_hours=hours, max_mb=max_mb)
    snaps = window_for_play(root, hours=hours)
    return _ok(
        {
            "enabled": True,
            "keep_hours": hours,
            "max_mb": max_mb,
            "data_root": str(root),
            "snapshots_in_window": len(snaps),
            "oldest_ts": snaps[0]["ts"] if snaps else None,
            "newest_ts": snaps[-1]["ts"] if snaps else None,
            "hint": "Play on the map scrubs radar + nearest saved track inside this window",
        }
    )


def handle_storms(params: dict, **kwargs) -> str:
    del params, kwargs
    cfg = _cfg()
    allow = bool(cfg.get("allow_live_coords_in_replies"))
    try:
        from weatherdesk.tracks import fetch_nhc_active_storms, short_range_from_nhc_motion
    except Exception:
        # Fallback: inline fetch
        try:
            status, data = _http_json("https://www.nhc.noaa.gov/CurrentStorms.json")
        except Exception as e:
            return _err(f"NHC fetch failed: {e}")
        if status != 200 or not isinstance(data, dict):
            return _err(f"NHC HTTP {status}")
        storms = []
        for s in data.get("activeStorms") or []:
            row = {
                "id": s.get("id"),
                "name": s.get("name"),
                "classification": s.get("classification"),
                "intensity_kt": s.get("intensity"),
                "movement_dir": s.get("movementDir"),
                "movement_speed_kt": s.get("movementSpeed"),
            }
            if allow:
                row["lat"] = s.get("latitudeNumeric")
                row["lon"] = s.get("longitudeNumeric")
            storms.append(row)
        return _ok({"count": len(storms), "storms": storms, "source": "nhc.CurrentStorms.json"})

    try:
        storms = fetch_nhc_active_storms()
    except Exception as e:
        return _err(f"NHC fetch failed: {e}")
    out = []
    for s in storms:
        row = {
            "id": s.get("id"),
            "name": s.get("name"),
            "classification": s.get("classification"),
            "intensity_kt": s.get("intensity_kt"),
            "movement_dir": s.get("movement_dir"),
            "movement_speed_kt": s.get("movement_speed_kt"),
            "advisory_url": s.get("advisory_url"),
        }
        if allow:
            row["lat"] = s.get("lat")
            row["lon"] = s.get("lon")
            tr = short_range_from_nhc_motion(s)
            if tr:
                row["short_track_hours"] = [p.get("t_hour") for p in tr.get("points") or []]
        out.append(row)
    return _ok({"count": len(out), "storms": out, "source": "nhc.CurrentStorms.json"})
