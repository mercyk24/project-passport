"""Command line entry point."""

import argparse
import os
import sys
import threading
import webbrowser

import uvicorn

from .config import LOOPBACK_HOSTS, Config
from .db import DatabaseDamaged, make_engine, prepare_database
from .main import create_app


def main() -> int:
    parser = argparse.ArgumentParser(prog="project-passport", description="Start Project Passport.")
    parser.add_argument("--host", default=os.environ.get("PASSPORT_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PASSPORT_PORT", "8765")))
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    args = parser.parse_args()

    if args.host not in LOOPBACK_HOSTS and os.environ.get("PASSPORT_ALLOW_REMOTE_BIND") != "1":
        print(
            f"Refusing to listen on {args.host}: there is no sign-in, so anyone who can reach this address "
            "could read your projects.\nSet PASSPORT_ALLOW_REMOTE_BIND=1 only if access is limited another way.",
            file=sys.stderr,
        )
        return 2

    config = Config.from_env()
    engine = make_engine(config)
    try:
        prepare_database(engine)
    except DatabaseDamaged as exc:
        print(
            f"The database is damaged and was left unchanged:\n  {exc}\n"
            "Restore a backup, or move the file away to start with an empty database.",
            file=sys.stderr,
        )
        return 1
    finally:
        engine.dispose()

    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, [f"http://localhost:{args.port}/"]).start()
    print(f"Project Passport: http://localhost:{args.port}/  (data: {config.data_dir})")
    uvicorn.run(create_app(config), host=args.host, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
