# Architecture

Cooking Companion is a single **full-Python** application. One FastAPI process
serves both a JSON API and a server-rendered HTML UI (Jinja2). There is no
separate frontend build or JavaScript toolchain.

## Layout

```
app/
  core/          Shared building blocks reused everywhere
    config.py        Typed settings (pydantic-settings)
    database.py      Engine, session factory, Base, get_db, init_db
    security.py      Password hashing + signed/opaque tokens
    pagination.py    PageParams / resolve_page_params / Page
    errors.py        AppError hierarchy + HTTP handlers
  models/        SQLAlchemy models (base.py holds shared mixins)
  schemas/       Pydantic request/response models
  api/           JSON API routers, mounted under /api
  services/      Business logic
  repositories/  Data-access layer over the ORM
  web/           Server-rendered UI
    templating.py    Jinja2 environment + render() helper
    routes/          UI routes
    templates/       Jinja2 templates
    static/          CSS and other static assets
  main.py        create_app() application factory
  cli.py         Command-line entry point
tests/           pytest suite
```

## Conventions

- **Shared first.** Cross-cutting helpers live in `app/core` and
  `app/models/base.py` and are reused by every feature rather than
  re-implemented per module.
- **Layers.** Routers stay thin: they validate input, call a service, and
  shape the response. Services hold business rules; repositories own database
  access.
- **Errors.** Domain code raises subclasses of `AppError`; a single handler
  turns them into consistent JSON responses.
- **Config.** All configuration flows through `Settings`; nothing reads
  environment variables directly.

## Data & sessions

The default database is SQLite for local development; any SQLAlchemy URL works.
Passwords are hashed with PBKDF2-HMAC-SHA256 (standard library, no native
dependencies). Session tokens are random and stored only as SHA-256
fingerprints.

## Testing

`pytest` runs against a fresh in-memory SQLite database per test. The
`get_db` dependency is overridden and a `StaticPool` keeps the in-memory
connection alive across the threaded test client.
