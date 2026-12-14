"""Storm track geometry — hurricane cones + severe/tornado short-range vectors.

Inspired by public NHC cone definition and NWS CAP eventMotionDescription.
Does not invent official NHC GIS; builds a local uncertainty cone from
forecast points + published circle radii, and short-range severe tracks
from motion vectors.
"""
from __future__ import annotations

import math
import re
import urllib.request
from typing import Any

# NHC Atlantic basin cone radii (n mi) for 2026 — from nhc.noaa.gov/aboutcone.shtml
# (error stats 2021–2025). Pacific table available; default Atlantic for US focus.
NHC_CONE_NM_ATLANTIC_2026 = {
    12: 25,
    24: 39,
    36: 49,
    48: 62,
    60: 77,
    72: 95,
    96: 134,
    120: 200,
}

NHC_CONE_NM_PACIFIC_2026 = {
    12: 25,
    24: 37,
    36: 48,
    48: 56,
    60: 66,
    72: 78,
    96: 106,
    120: 138,
}

NM_TO_KM = 1.852
KT_TO_KMH = 1.852
KT_TO_MPH = 1.15078

MOTION_RE = re.compile(
    r"(?P<ts>\d{4}-\d{2}-\d{2}T[^\.]+).*?storm.*?(?P<deg>\d+)DEG.*?(?P<kt>\d+)KT"
    r".*?(?P<coords>(?:-?\d+\.?\d*,-?\d+\.?\d*(?:\s+|$))+)",
    re.I,
)


def destination_point(lat: float, lon: float, bearing_deg: float, dist_km: float) -> tuple[float, float]:
    R = 6371.0088
    brng = math.radians(bearing_deg)
    φ1, λ1 = math.radians(lat), math.radians(lon)
    δ = dist_km / R
    φ2 = math.asin(math.sin(φ1) * math.cos(δ) + math.cos(φ1) * math.sin(δ) * math.cos(brng))
    λ2 = λ1 + math.atan2(
        math.sin(brng) * math.sin(δ) * math.cos(φ1),
        math.cos(δ) - math.sin(φ1) * math.sin(φ2),
    )
    return math.degrees(φ2), (math.degrees(λ2) + 540) % 360 - 180


def bearing_cardinal(deg: float) -> str:
    dirs = [
        "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
        "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
    ]
    return dirs[int((deg % 360) / 22.5 + 0.5) % 16]


def parse_event_motion(raw: str | None) -> dict | None:
    """Parse NWS CAP eventMotionDescription into a short-range track seed."""
    if not raw:
        return None
    m = MOTION_RE.search(raw)
    if not m:
        return None
    coords = []
    for pair in m.group("coords").split():
        try:
            la, lo = pair.split(",")
            coords.append((float(la), float(lo)))
        except Exception:
            continue
    if not coords:
        return None
    kt = float(m.group("kt"))
    return {
        "kind": "severe_vector",
        "time": m.group("ts"),
        "bearing_deg": float(m.group("deg")),
        "speed_kt": kt,
        "speed_mph": round(kt * KT_TO_MPH, 1),
        "speed_kmh": round(kt * KT_TO_KMH, 1),
        "lat": coords[0][0],
        "lon": coords[0][1],
        "polyline": [{"lat": a, "lon": b} for a, b in coords],
        "cardinal": bearing_cardinal(float(m.group("deg"))),
        "raw": raw,
    }


def project_severe_track(motion: dict, minutes=(0, 15, 30, 45, 60)) -> dict:
    """NOW…+60 style marks from a severe/tornado motion vector (SCIT-like)."""
    pts = []
    for mins in minutes:
        la, lo = destination_point(
            motion["lat"],
            motion["lon"],
            motion["bearing_deg"],
            motion["speed_kmh"] * (mins / 60.0),
        )
        label = "NOW" if mins == 0 else f"+{mins}"
        pts.append({"lat": la, "lon": lo, "t_min": mins, "label": label})
    return {
        "kind": "severe_track",
        "motion": {k: v for k, v in motion.items() if k != "raw"},
        "points": pts,
    }


def circle_polygon(lat: float, lon: float, radius_km: float, n: int = 48) -> list[list[float]]:
    ring = []
    for i in range(n):
        brng = (360.0 * i) / n
        la, lo = destination_point(lat, lon, brng, radius_km)
        ring.append([lo, la])  # GeoJSON lon,lat
    ring.append(ring[0])
    return ring


def build_uncertainty_cone(
    forecast_points: list[dict],
    *,
    basin: str = "atlantic",
) -> dict:
    """NHC-style cone: circles at forecast hours, then outer envelope as MultiPolygon-ish rings.

    forecast_points: [{lat, lon, hour}] where hour in NHC table keys.
    Official products also ship KMZ; this is a local reconstruction for the desk map.
    """
    table = NHC_CONE_NM_PACIFIC_2026 if basin.lower().startswith("p") else NHC_CONE_NM_ATLANTIC_2026
    circles = []
    for pt in forecast_points:
        hour = int(pt.get("hour") or 0)
        # nearest table key
        key = min(table.keys(), key=lambda k: abs(k - hour)) if hour else 12
        nm = table[key]
        circles.append(
            {
                "lat": float(pt["lat"]),
                "lon": float(pt["lon"]),
                "hour": hour or key,
                "radius_nm": nm,
                "radius_km": nm * NM_TO_KM,
                "ring": circle_polygon(float(pt["lat"]), float(pt["lon"]), nm * NM_TO_KM),
            }
        )
    track_line = [[float(p["lon"]), float(p["lat"])] for p in forecast_points]
    return {
        "kind": "hurricane_cone",
        "basin": basin,
        "track": {"type": "LineString", "coordinates": track_line},
        "circles": circles,
        "note": "Local cone from NHC published radii + forecast points — not an official NHC graphic",
    }


def fetch_nhc_active_storms(timeout: float = 30) -> list[dict]:
    """CurrentStorms.json — positions + advisory links (no private data)."""
    url = "https://www.nhc.noaa.gov/CurrentStorms.json"
    req = urllib.request.Request(url, headers={"User-Agent": "HermesWeatherDesk/0.2"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json_load(r)
    storms = []
    for s in data.get("activeStorms") or []:
        storms.append(
            {
                "id": s.get("id"),
                "name": s.get("name"),
                "classification": s.get("classification"),
                "intensity_kt": s.get("intensity"),
                "pressure_mb": s.get("pressure"),
                "lat": s.get("latitudeNumeric"),
                "lon": s.get("longitudeNumeric"),
                "movement_dir": s.get("movementDir"),
                "movement_speed_kt": s.get("movementSpeed"),
                "last_update": s.get("lastUpdate"),
                "forecast_track_kmz": ((s.get("forecastTrack") or {}).get("kmzFile")),
                "cone_kmz": ((s.get("trackCone") or {}).get("kmzFile")),
                "advisory_url": ((s.get("publicAdvisory") or {}).get("url")),
            }
        )
    return storms


def json_load(resp) -> Any:
    import json

    return json.load(resp)


def short_range_from_nhc_motion(storm: dict) -> dict | None:
    """Turn NHC current motion into a 0–6h projected line (coarse, not the 5-day cone)."""
    if storm.get("lat") is None or storm.get("lon") is None:
        return None
    if storm.get("movement_dir") is None or storm.get("movement_speed_kt") is None:
        return None
    kt = float(storm["movement_speed_kt"])
    motion = {
        "kind": "tropical_vector",
        "event": f"{storm.get('classification') or 'TC'} {storm.get('name')}",
        "bearing_deg": float(storm["movement_dir"]),
        "speed_kt": kt,
        "speed_mph": round(kt * KT_TO_MPH, 1),
        "speed_kmh": round(kt * KT_TO_KMH, 1),
        "lat": float(storm["lat"]),
        "lon": float(storm["lon"]),
        "cardinal": bearing_cardinal(float(storm["movement_dir"])),
    }
    # longer marks for tropical: 0, 3h, 6h, 12h
    pts = []
    for hours in (0, 3, 6, 12):
        la, lo = destination_point(
            motion["lat"], motion["lon"], motion["bearing_deg"], motion["speed_kmh"] * hours
        )
        pts.append({"lat": la, "lon": lo, "t_hour": hours, "label": "NOW" if hours == 0 else f"+{hours}h"})
    return {"kind": "tropical_short_track", "motion": motion, "points": pts}
