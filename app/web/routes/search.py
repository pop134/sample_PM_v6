"""The search screen.

A plain GET form: the query and filters live in the URL, so a search is
bookmarkable, shareable, and survives the back button without a resubmission
warning.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import resolve_page_params
from app.models.search import ENTITY_RECIPE, ENTITY_TAG, ENTITY_TYPES, ENTITY_USER
from app.models.user import User
from app.services import search as search_service
from app.web.auth import optional_web_user
from app.web.templating import render

router = APIRouter(tags=["web"])

# Labels for the kind filter, in the order they are offered.
KIND_LABELS: dict[str, str] = {
    ENTITY_RECIPE: "Recipes",
    ENTITY_USER: "People",
    ENTITY_TAG: "Tags",
}

# Where a hit of each kind leads. Tags link back into a filtered search
# rather than to a page of their own, since a tag is a way of narrowing.
# People have no page to link to yet; a person's page arrives with the
# discovery work, and an entry with no link beats one that leads nowhere.
HIT_LINKS: dict[str, str | None] = {
    ENTITY_RECIPE: "/recipes/{id}",
    ENTITY_USER: None,
    ENTITY_TAG: "/search?q={title}&type=tag",
}


@router.get("/search", response_class=HTMLResponse)
def search_page(
    request: Request,
    q: str = Query("", max_length=200),
    type: list[str] | None = Query(None),
    tag: str = Query(""),
    page: int = Query(1, ge=1),
    user: User | None = Depends(optional_web_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    kinds = [value for value in (type or []) if value in ENTITY_TYPES]
    tags = [value for value in tag.split(",") if value.strip()]

    params = resolve_page_params(page=page, size=20)
    results = search_service.search(db, q, params, entity_types=kinds, tags=tags)

    hits = [
        {
            "title": row.title,
            "subtitle": row.subtitle,
            "kind": row.entity_type,
            "kind_label": KIND_LABELS.get(row.entity_type, row.entity_type),
            "href": _href(row.entity_type, row.entity_id, row.title),
        }
        for row in results.items
    ]

    return render(
        request,
        "search.html",
        {
            "current_user": user,
            "query": q,
            "selected_kinds": kinds,
            "tag_filter": tag,
            "kind_labels": KIND_LABELS,
            "hits": hits,
            "page": results,
            # Distinguishes "you have not searched yet" from "nothing matched",
            # which need different things said to them.
            "searched": bool(q.strip() or tags),
            "query_string": _query_string(q, kinds, tag),
        },
    )


def _href(kind: str, entity_id: int, title: str) -> str | None:
    template = HIT_LINKS.get(kind)
    if template is None:
        return None
    from urllib.parse import quote

    return template.format(id=entity_id, title=quote(title))


def _query_string(q: str, kinds: list[str], tag: str) -> str:
    """Rebuild the current search as a query string, for the page links."""

    from urllib.parse import urlencode

    parts: list[tuple[str, str]] = [("q", q)]
    parts.extend(("type", kind) for kind in kinds)
    if tag:
        parts.append(("tag", tag))
    return urlencode(parts)
