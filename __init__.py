"""Hermes Weather Desk — native Hermes plugin.

Install:
  hermes plugins install PabloTheThinker/hermes-weather-desk
  hermes plugins enable hermes-weather-desk
  hermes plugins config hermes-weather-desk   # set site_lat / site_lon

Or symlink for local dev:
  ln -s /path/to/hermes-weather-desk \"$HERMES_HOME/plugins/hermes-weather-desk\"
"""
from __future__ import annotations

import logging
from pathlib import Path

from . import schemas, tools

logger = logging.getLogger(__name__)

__plugin_name__ = "hermes-weather-desk"
__plugin_version__ = "0.2.0"


def register(ctx):
    """Wire tools + bundled skill for Hermes Weather Desk."""
    tools.bind_ctx(ctx)

    ctx.register_tool(
        name="weather_forecast",
        toolset="hermes_weather_desk",
        schema=schemas.WEATHER_FORECAST,
        handler=tools.handle_forecast,
    )
    ctx.register_tool(
        name="weather_locate_status",
        toolset="hermes_weather_desk",
        schema=schemas.WEATHER_LOCATE_STATUS,
        handler=tools.handle_locate_status,
    )
    ctx.register_tool(
        name="weather_desk_status",
        toolset="hermes_weather_desk",
        schema=schemas.WEATHER_DESK_STATUS,
        handler=tools.handle_desk_status,
    )
    ctx.register_tool(
        name="weather_desk_refresh",
        toolset="hermes_weather_desk",
        schema=schemas.WEATHER_DESK_REFRESH,
        handler=tools.handle_desk_refresh,
    )
    ctx.register_tool(
        name="weather_history_status",
        toolset="hermes_weather_desk",
        schema=schemas.WEATHER_HISTORY_STATUS,
        handler=tools.handle_history_status,
    )
    ctx.register_tool(
        name="weather_storms",
        toolset="hermes_weather_desk",
        schema=schemas.WEATHER_STORMS,
        handler=tools.handle_storms,
    )

    # Bundle skill if host supports it
    skill_dir = Path(__file__).parent / "skills" / "hermes-weather-desk"
    if skill_dir.is_dir() and hasattr(ctx, "register_skill"):
        try:
            ctx.register_skill(skill_dir)
        except Exception as e:
            logger.debug("register_skill skipped: %s", e)

    logger.info("hermes-weather-desk registered")
