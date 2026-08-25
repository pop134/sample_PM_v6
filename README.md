# Cooking Companion

A full-Python web application that helps people cook: browse and follow
step-by-step recipes, take and save photos of their dishes, log cooking
sessions, and review and rate each other's cooking.

The entire stack is Python. The HTTP API and the server-rendered user
interface run inside one [FastAPI](https://fastapi.tiangolo.com/) process,
with [Jinja2](https://jinja.palletsprojects.com/) templates for the UI —
there is no separate JavaScript build step.

## Status

Early development. This branch is the project trunk; features land through
small, reviewable pull requests that stack on one another.

## Tech stack

- **Web framework:** FastAPI (JSON API + server-rendered HTML)
- **Templating:** Jinja2
- **Data:** SQLAlchemy 2.x, SQLite for local development
- **Config:** pydantic-settings
- **Tests:** pytest + Starlette/httpx test client

## License

Released under the MIT License. See [LICENSE](LICENSE).
