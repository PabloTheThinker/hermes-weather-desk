"""weatherdesk CLI — serve map + locate + forecast + storm tracks."""
from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="weatherdesk", description="Hermes Weather Desk")
    sub = ap.add_subparsers(dest="cmd")

    p_serve = sub.add_parser("serve", help="Serve map + locate + forecast + storms APIs")
    p_serve.add_argument("--config", default="config.yaml")
    p_serve.add_argument("--host", default=None)
    p_serve.add_argument("--port", type=int, default=None)

    p_refresh = sub.add_parser("refresh", help="Regenerate map once (no server)")
    p_refresh.add_argument("--config", default="config.yaml")

    p_hist = sub.add_parser("history", help="Show local replay history stats")
    p_hist.add_argument("--config", default="config.yaml")

    sub.add_parser("version", help="Print version")
    args = ap.parse_args(argv)

    if args.cmd == "version" or args.cmd is None:
        from weatherdesk import __version__

        print(__version__)
        if args.cmd is None:
            print("Commands: serve | refresh | history | version", file=sys.stderr)
        return 0

    if args.cmd == "serve":
        from weatherdesk.server import serve

        serve(args.config, host=args.host, port=args.port)
        return 0

    if args.cmd == "refresh":
        from pathlib import Path

        from weatherdesk.config import data_root, load_config
        from weatherdesk.server import write_map

        path = Path(args.config)
        cfg = load_config(path)
        root = data_root(cfg, path if path.is_file() else None)
        meta = write_map(cfg, root)
        print(meta)
        return 0

    if args.cmd == "history":
        from pathlib import Path

        from weatherdesk.config import data_root, load_config
        from weatherdesk.history import prune, window_for_play

        path = Path(args.config)
        cfg = load_config(path)
        root = data_root(cfg, path if path.is_file() else None)
        h = cfg.get("history") or {}
        prune(root, keep_hours=float(h.get("keep_hours") or 2), max_mb=float(h.get("max_mb") or 256))
        snaps = window_for_play(root, hours=float(h.get("keep_hours") or 2))
        print(
            {
                "data_root": str(root),
                "snapshots": len(snaps),
                "keep_hours": h.get("keep_hours"),
                "max_mb": h.get("max_mb"),
            }
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
