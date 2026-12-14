"""Config-driven Weather Desk HTTP server — brand-neutral, user sites only."""
from __future__ import annotations

import json
import os
import queue
import secrets as secretslib
import threading
import time
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from weatherdesk.config import data_root, load_config, primary_site, sites_configured
from weatherdesk.history import append_snapshot, prune, window_for_play
from weatherdesk.maphtml import build_map_html
from weatherdesk.tracks import (
    fetch_nhc_active_storms,
    parse_event_motion,
    project_severe_track,
    short_range_from_nhc_motion,
)

UA = "HermesWeatherDesk/0.2"
MAX_BODY = 32_768

_subscribers: list[queue.Queue] = []
_sub_lock = threading.Lock()
_forecast_cache: dict | None = None
_forecast_cache_at = 0.0
FORECAST_TTL = 600


def _http_json(url: str, timeout: float = 30) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def rainviewer_frames() -> dict:
    try:
        data = _http_json("https://api.rainviewer.com/public/weather-maps.json")
        host = data.get("host") or "https://tilecache.rainviewer.com"
        past = (data.get("radar") or {}).get("past") or []
        nowcast = (data.get("radar") or {}).get("nowcast") or []
        frames = [{"time": f.get("time"), "path": f.get("path")} for f in past + nowcast]
        return {"provider": "rainviewer", "host": host, "frames": frames}
    except Exception:
        return {"provider": "mesonet", "host": None, "frames": []}


def fetch_alerts_for_sites(sites: list[dict]) -> list[dict]:
    feats: list[dict] = []
    seen = set()
    for s in sites:
        url = f"https://api.weather.gov/alerts/active?point={s['lat']},{s['lon']}"
        try:
            data = _http_json(url)
        except Exception:
            continue
        for f in data.get("features") or []:
            pid = (f.get("properties") or {}).get("id") or id(f)
            if pid in seen:
                continue
            seen.add(pid)
            feats.append(f)
    # Also tropical-related national alerts near sites via area is heavy; point is enough for v1
    return enrich_geometries(feats)


def enrich_geometries(feats: list[dict]) -> list[dict]:
    cache: dict[str, dict] = {}
    for f in feats:
        if f.get("geometry"):
            continue
        zones = (f.get("properties") or {}).get("affectedZones") or []
        geoms = []
        for zurl in zones[:24]:
            try:
                if zurl not in cache:
                    cache[zurl] = _http_json(zurl)
                zg = (cache[zurl] or {}).get("geometry")
                if zg:
                    geoms.append(zg)
            except Exception:
                continue
        if len(geoms) == 1:
            f["geometry"] = geoms[0]
        elif geoms:
            f["geometry"] = {"type": "GeometryCollection", "geometries": geoms}
    return feats


def motions_from_alerts(alerts: list[dict]) -> list[dict]:
    out = []
    for f in alerts:
        p = f.get("properties") or {}
        md = (p.get("parameters") or {}).get("eventMotionDescription")
        if isinstance(md, list):
            md = md[0] if md else None
        parsed = parse_event_motion(md)
        if parsed:
            parsed["event"] = p.get("event")
            out.append(parsed)
    return out


def ensure_token(data: Path, cfg: dict) -> str:
    tok = (cfg.get("server") or {}).get("locate_token") or ""
    if tok and tok != "change-me":
        return tok
    path = data / "locate-token"
    if path.is_file():
        t = path.read_text().strip()
        if t:
            return t
    t = secretslib.token_urlsafe(24)
    path.write_text(t + "\n")
    os.chmod(path, 0o600)
    return t


def write_map(cfg: dict, root: Path) -> dict:
    sites = sites_configured(cfg)
    if not sites:
        raise RuntimeError("Configure at least one site lat/lon in config.yaml (sites:)")
    alerts = fetch_alerts_for_sites(sites)
    motions = motions_from_alerts(alerts)
    severe = [project_severe_track(m) for m in motions]
    tropical_tracks = []
    storms_meta = []
    if (cfg.get("map") or {}).get("show_hurricanes", True):
        try:
            storms_meta = fetch_nhc_active_storms()
            for s in storms_meta:
                tr = short_range_from_nhc_motion(s)
                if tr:
                    tropical_tracks.append(tr)
        except Exception as e:
            storms_meta = [{"error": str(e)}]
    rv = rainviewer_frames() if (cfg.get("map") or {}).get("show_radar", True) else None

    hist_cfg = cfg.get("history") or {}
    if hist_cfg.get("enabled", True):
        append_snapshot(
            root,
            radar_frames=(rv or {}).get("frames") or [],
            tracks=motions,
            alerts_summary=[
                {
                    "event": (f.get("properties") or {}).get("event"),
                    "ends": (f.get("properties") or {}).get("ends"),
                }
                for f in alerts
            ],
            meta={"sites": [{"label": s["label"]} for s in sites]},
        )
        prune(
            root,
            keep_hours=float(hist_cfg.get("keep_hours") or 2),
            max_mb=float(hist_cfg.get("max_mb") or 256),
        )
    replay = window_for_play(root, hours=float(hist_cfg.get("keep_hours") or 2))
    hist_chips = []
    for snap in replay[-24:]:
        for t in snap.get("tracks") or []:
            hist_chips.append({**t, "captured_at": snap.get("ts")})

    alert_fc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": f.get("geometry"),
                "properties": f.get("properties") or {},
            }
            for f in alerts
            if any(
                k in ((f.get("properties") or {}).get("event") or "").lower()
                for k in (
                    "tornado",
                    "severe thunderstorm",
                    "hurricane",
                    "tropical",
                    "storm surge",
                )
            )
        ],
    }
    html = build_map_html(
        sites=sites,
        alerts=alert_fc,
        severe_tracks=severe,
        tropical=tropical_tracks,
        rainviewer=rv,
        hist_chips=hist_chips,
        replay=[{"ts": s.get("ts"), "tracks": s.get("tracks") or []} for s in replay],
        theme=str((cfg.get("map") or {}).get("theme") or "neutral"),
    )
    map_dir = root / "map"
    map_dir.mkdir(parents=True, exist_ok=True)
    (map_dir / "index.html").write_text(html)
    (map_dir / "weather-live.html").write_text(html)
    meta = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sites": [{"label": s["label"]} for s in sites],
        "alerts": len(alerts),
        "severe_tracks": len(severe),
        "tropical": len(tropical_tracks),
        "replay_snaps": len(replay),
        "storms": [
            {"id": s.get("id"), "name": s.get("name"), "class": s.get("classification")}
            for s in storms_meta
            if isinstance(s, dict) and s.get("id")
        ],
    }
    (map_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def make_handler(cfg: dict, root: Path, token: str):
    map_dir = root / "map"
    locate_path = root / "locate.json"
    forecast_cfg = cfg.get("forecast") or {}

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(map_dir), **k)

        def log_message(self, format, *args):
            sys_stderr = __import__("sys").stderr
            sys_stderr.write("%s - %s\n" % (self.address_string(), format % args))

        def _json(self, code: int, obj: Any):
            body = json.dumps(obj, default=str).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _auth_ok(self) -> bool:
            auth = self.headers.get("Authorization") or ""
            if auth.startswith("Bearer ") and auth[7:].strip() == token:
                return True
            # also accept ?token=
            from urllib.parse import urlparse, parse_qs

            q = parse_qs(urlparse(self.path).query)
            return (q.get("token") or [None])[0] == token

        def do_GET(self):
            from urllib.parse import urlparse

            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                return super().do_GET()
            if path == "/api/refresh":
                try:
                    meta = write_map(cfg, root)
                    return self._json(200, {"ok": True, **meta})
                except Exception as e:
                    return self._json(500, {"ok": False, "error": str(e)})
            if path == "/api/history":
                hist = cfg.get("history") or {}
                snaps = window_for_play(root, hours=float(hist.get("keep_hours") or 2))
                return self._json(
                    200,
                    {
                        "keep_hours": hist.get("keep_hours"),
                        "max_mb": hist.get("max_mb"),
                        "snapshots": len(snaps),
                        "oldest_ts": snaps[0]["ts"] if snaps else None,
                        "newest_ts": snaps[-1]["ts"] if snaps else None,
                    },
                )
            if path == "/api/storms":
                try:
                    return self._json(200, {"storms": fetch_nhc_active_storms()})
                except Exception as e:
                    return self._json(502, {"error": str(e)})
            if path == "/api/forecast":
                return self._json(200, get_forecast(cfg, locate_path))
            if path == "/api/locate":
                if not locate_path.is_file():
                    self.send_response(204)
                    self.end_headers()
                    return
                loc = json.loads(locate_path.read_text())
                age = int(time.time()) - int(loc.get("received_unix") or 0)
                pub = {
                    "ok": True,
                    "fresh": age < 900,
                    "age_s": age,
                    "accuracy_m": loc.get("accuracy_m"),
                    "source": loc.get("source"),
                    "ts": loc.get("ts"),
                }
                if (cfg.get("privacy") or {}).get("allow_live_coords_in_replies"):
                    pub["lat"] = loc.get("lat")
                    pub["lon"] = loc.get("lon")
                return self._json(200, pub)
            if path == "/api/locate/stream":
                return self._sse()
            return super().do_GET()

        def do_POST(self):
            from urllib.parse import urlparse

            path = urlparse(self.path).path
            if path != "/api/locate":
                return self._json(404, {"error": "not found"})
            if not self._auth_ok():
                return self._json(401, {"error": "unauthorized"})
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                return self._json(413, {"error": "body too large"})
            raw = self.rfile.read(n)
            try:
                payload = json.loads(raw.decode() or "{}")
            except Exception:
                return self._json(400, {"error": "bad json"})
            out = {
                "lat": float(payload["lat"]),
                "lon": float(payload["lon"]),
                "accuracy_m": float(payload.get("accuracy_m") or 0) or None,
                "ts": payload.get("ts") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "source": str(payload.get("source") or "phone")[:40],
                "device": str(payload.get("device") or "phone")[:40],
                "received_unix": int(time.time()),
            }
            if (cfg.get("privacy") or {}).get("store_locate", True):
                locate_path.write_text(json.dumps(out, indent=2))
                os.chmod(locate_path, 0o600)
            pub = {
                "ok": True,
                "fresh": True,
                "age_s": 0,
                "accuracy_m": out.get("accuracy_m"),
                "source": out.get("source"),
                "ts": out.get("ts"),
            }
            if (cfg.get("privacy") or {}).get("allow_live_coords_in_replies"):
                pub["lat"] = out["lat"]
                pub["lon"] = out["lon"]
            broadcast(pub)
            return self._json(200, pub)

        def _sse(self):
            q: queue.Queue = queue.Queue(maxsize=8)
            with _sub_lock:
                _subscribers.append(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            try:
                self.wfile.write(b": keepalive\n\n")
                self.wfile.flush()
                while True:
                    try:
                        item = q.get(timeout=15)
                        self.wfile.write(f"data: {json.dumps(item)}\n\n".encode())
                        self.wfile.flush()
                    except queue.Empty:
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
            except Exception:
                pass
            finally:
                with _sub_lock:
                    if q in _subscribers:
                        _subscribers.remove(q)

    return Handler


def broadcast(pub: dict) -> None:
    with _sub_lock:
        subs = list(_subscribers)
    for q in subs:
        try:
            q.put_nowait(pub)
        except Exception:
            pass


def get_forecast(cfg: dict, locate_path: Path) -> dict:
    global _forecast_cache, _forecast_cache_at
    now = time.time()
    if _forecast_cache and (now - _forecast_cache_at) < FORECAST_TTL:
        return _forecast_cache
    site = primary_site(cfg)
    lat, lon = float(site["lat"]), float(site["lon"])
    if locate_path.is_file():
        try:
            loc = json.loads(locate_path.read_text())
            age = int(time.time()) - int(loc.get("received_unix") or 0)
            if age < 900:
                lat, lon = float(loc["lat"]), float(loc["lon"])
        except Exception:
            pass
    if lat == 0.0 and lon == 0.0:
        return {"ok": False, "error": "configure sites in config.yaml"}
    fc = cfg.get("forecast") or {}
    hours = int(fc.get("hours") or 12)
    temp_unit = str(fc.get("temperature_unit") or "fahrenheit")
    wind_unit = str(fc.get("wind_unit") or "mph")
    precip_unit = "inch" if temp_unit == "fahrenheit" else "mm"
    q = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,weather_code,wind_speed_10m,precipitation",
            "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code,wind_speed_10m",
            "forecast_days": 2,
            "timezone": "auto",
            "wind_speed_unit": wind_unit,
            "temperature_unit": temp_unit,
            "precipitation_unit": precip_unit,
        }
    )
    raw = _http_json(f"https://api.open-meteo.com/v1/forecast?{q}")
    cur = raw.get("current") or {}
    hourly = raw.get("hourly") or {}
    times = hourly.get("time") or []
    start = times.index(cur["time"]) if cur.get("time") in times else 0
    out_hours = []
    for i in range(start, min(start + hours, len(times))):
        out_hours.append(
            {
                "time": times[i],
                "temp": (hourly.get("temperature_2m") or [None])[i],
                "precip_prob": (hourly.get("precipitation_probability") or [None])[i],
                "weather_code": (hourly.get("weather_code") or [None])[i],
            }
        )
    max_prob = max((h.get("precip_prob") or 0) for h in out_hours) if out_hours else 0
    result = {
        "ok": True,
        "site_label": site.get("label"),
        "headline": f"Precip odds up to {max_prob}% next {hours}h" if max_prob else f"Quiet next {hours}h",
        "current": cur,
        "hourly": out_hours,
    }
    _forecast_cache = result
    _forecast_cache_at = now
    return result


def serve(config_path: str | Path, host: str | None = None, port: int | None = None) -> None:
    path = Path(config_path)
    cfg = load_config(path)
    root = data_root(cfg, path if path.is_file() else None)
    token = ensure_token(root, cfg)
    host = host or (cfg.get("server") or {}).get("host") or "127.0.0.1"
    port = int(port or (cfg.get("server") or {}).get("port") or 3215)
    try:
        write_map(cfg, root)
    except Exception as e:
        print(f"initial map build deferred: {e}", flush=True)
    handler = make_handler(cfg, root, token)
    httpd = ThreadingHTTPServer((host, port), handler)
    print(f"weatherdesk serve http://{host}:{port}/  data={root}", flush=True)
    print("APIs: /api/forecast /api/locate /api/locate/stream /api/refresh /api/history /api/storms", flush=True)
    httpd.serve_forever()
