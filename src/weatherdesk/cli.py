"""Minimal CLI stub — full server lands as the public remake continues."""
from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="weatherdesk", description="hermes-weather-desk")
    sub = ap.add_subparsers(dest="cmd")
    p_serve = sub.add_parser("serve", help="Serve map + locate + forecast APIs")
    p_serve.add_argument("--config", default="config.yaml")
    p_serve.add_argument("--host", default=None)
    p_serve.add_argument("--port", type=int, default=None)
    sub.add_parser("version", help="Print version")
    args = ap.parse_args(argv)

    if args.cmd == "version" or args.cmd is None:
        from weatherdesk import __version__

        print(__version__)
        if args.cmd is None:
            print("Commands: serve | version — see README.md", file=sys.stderr)
        return 0

    if args.cmd == "serve":
        print(
            "weatherdesk serve: public server module is scaffolding in this repo.\n"
            "House installs currently use the private Environment Desk scripts;\n"
            "API contract is documented in README.md.",
            file=sys.stderr,
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
