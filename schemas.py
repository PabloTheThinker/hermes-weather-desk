"""Tool schemas for Hermes Weather Desk."""

WEATHER_FORECAST = {
    "name": "weather_forecast",
    "description": (
        "Short-range weather prediction for the configured site pin "
        "(Open-Meteo). Returns headline, current conditions, and hourly precip odds. "
        "Requires site_lat/site_lon in plugin config."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "hours": {
                "type": "integer",
                "description": "Override forecast hours (1–48). Default from plugin config.",
            },
            "lat": {
                "type": "number",
                "description": "Optional one-shot latitude override (do not invent).",
            },
            "lon": {
                "type": "number",
                "description": "Optional one-shot longitude override (do not invent).",
            },
        },
        "required": [],
    },
}

WEATHER_LOCATE_STATUS = {
    "name": "weather_locate_status",
    "description": (
        "Read consent location status from the optional Weather Desk HTTP server "
        "(GET /api/locate). Does not poll the phone itself. "
        "Respects allow_live_coords_in_replies — may omit lat/lon."
    ),
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}

WEATHER_DESK_STATUS = {
    "name": "weather_desk_status",
    "description": (
        "Check whether the optional local Weather Desk HTTP server is reachable "
        "and report configured site label (not raw coords unless allowed)."
    ),
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}

WEATHER_DESK_REFRESH = {
    "name": "weather_desk_refresh",
    "description": (
        "Ask the optional Weather Desk HTTP server to regenerate the live map "
        "(GET /api/refresh). No-op useful error if the server is not running."
    ),
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}

WEATHER_HISTORY_STATUS = {
    "name": "weather_history_status",
    "description": (
        "Report local Play/replay history retention: kept snapshots, window hours, "
        "disk use. Does not dump coordinates."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "hours": {
                "type": "number",
                "description": "Override window hours for the count (default from config).",
            }
        },
        "required": [],
    },
}

WEATHER_STORMS = {
    "name": "weather_storms",
    "description": (
        "Active NHC tropical cyclones (CurrentStorms.json) plus optional short-range "
        "motion. Names/intensity only unless allow_live_coords_in_replies. "
        "For map cones, run the local weatherdesk serve."
    ),
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}

