"""Command-line entry point for running and inspecting the application."""

from __future__ import annotations

import argparse

from app.core.config import get_settings
from app.core.database import init_db


def _run(host: str, port: int, reload: bool) -> None:
    import uvicorn

    uvicorn.run("app.main:app", host=host, port=port, reload=reload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cooking-companion")
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="Run the web server")
    run.add_argument("--host", default="127.0.0.1")
    run.add_argument("--port", type=int, default=8000)
    run.add_argument("--reload", action="store_true")

    sub.add_parser("init-db", help="Create database tables")
    sub.add_parser("reindex", help="Rebuild the search index from scratch")
    sub.add_parser("info", help="Print resolved configuration")

    args = parser.parse_args(argv)

    if args.command == "run":
        _run(args.host, args.port, args.reload)
    elif args.command == "init-db":
        init_db()
        print("Database schema is up to date.")
    elif args.command == "reindex":
        # Incremental indexing keeps the index current in normal use; this is
        # for after a change to what gets indexed, or to repair a stale index.
        from app.core.database import SessionLocal
        from app.services import search as search_service

        with SessionLocal() as session:
            count = search_service.rebuild(session)
        print(f"Indexed {count} documents.")
    elif args.command == "info":
        settings = get_settings()
        print(f"app:         {settings.app_name}")
        print(f"environment: {settings.environment}")
        print(f"database:    {settings.database_url}")
    else:
        parser.print_help()
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
