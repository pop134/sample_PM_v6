"""Maintaining and querying the search index.

Indexing is written as *upsert one document* rather than *rebuild everything*,
so keeping the index current costs one row write when a recipe is saved. A
full rebuild exists as well, for when the indexed shape itself changes.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import Page, PageParams
from app.core.text import keyword_blob, tokenize
from app.models.recipe import Recipe, Tag
from app.models.search import (
    ENTITY_RECIPE,
    ENTITY_TAG,
    ENTITY_USER,
    SearchDocument,
)
from app.models.user import User
from app.repositories.search import SearchRepository


def _upsert(
    db: Session,
    entity_type: str,
    entity_id: int,
    *,
    title: str,
    subtitle: str | None,
    keywords: str,
    tag_keywords: str = " ",
) -> SearchDocument:
    repo = SearchRepository(db)
    document = repo.get_document(entity_type, entity_id)
    if document is None:
        document = SearchDocument(entity_type=entity_type, entity_id=entity_id)
    document.title = title
    document.subtitle = subtitle
    document.keywords = keywords
    document.tag_keywords = tag_keywords
    if document.id is None:
        # Add only once every column is populated: the base repository flushes
        # on add, and a half-built row would hit the NOT NULL constraints.
        repo.add(document)
    return document


def index_recipe(db: Session, recipe: Recipe) -> None:
    """Index a published recipe; drop it from the index while it is a draft.

    A draft is not merely ranked lower — it is absent, so search can never be
    the way somebody discovers a recipe they are not allowed to open.
    """

    if not recipe.is_published:
        remove_document(db, ENTITY_RECIPE, recipe.id)
        return

    tag_names = [tag.name for tag in recipe.tags]
    _upsert(
        db,
        ENTITY_RECIPE,
        recipe.id,
        title=recipe.title,
        subtitle=recipe.description,
        # Ingredient names are indexed too, so "anchovy" finds the recipes
        # that use one even when the title never says so.
        keywords=keyword_blob(
            recipe.title,
            recipe.description,
            " ".join(ingredient.name for ingredient in recipe.ingredients),
            " ".join(tag_names),
        ),
        tag_keywords=keyword_blob(" ".join(tag_names)),
    )


def index_user(db: Session, user: User) -> None:
    """Index a person by username and profile text, never by email."""

    profile = user.profile
    _upsert(
        db,
        ENTITY_USER,
        user.id,
        title=user.username,
        subtitle=(profile.bio if profile else None),
        # Email is deliberately excluded: an address should not be a way to
        # look somebody up, and indexing it would make it one.
        keywords=keyword_blob(
            user.username,
            profile.display_name if profile else None,
            profile.bio if profile else None,
        ),
    )


def index_tag(db: Session, tag: Tag) -> None:
    _upsert(
        db,
        ENTITY_TAG,
        tag.id,
        title=tag.name,
        subtitle=None,
        keywords=keyword_blob(tag.name),
        tag_keywords=keyword_blob(tag.name),
    )


def remove_document(db: Session, entity_type: str, entity_id: int) -> None:
    """Drop a document if present; deleting an unindexed entity is not an error."""

    repo = SearchRepository(db)
    document = repo.get_document(entity_type, entity_id)
    if document is not None:
        repo.delete(document)


def rebuild(db: Session) -> int:
    """Reindex everything from scratch and return the document count."""

    for document in db.scalars(select(SearchDocument)).all():
        db.delete(document)
    db.flush()

    for recipe in db.scalars(select(Recipe)).all():
        index_recipe(db, recipe)
    for user in db.scalars(select(User)).all():
        index_user(db, user)
    for tag in db.scalars(select(Tag)).all():
        index_tag(db, tag)
    db.commit()
    return len(db.scalars(select(SearchDocument)).all())


def search(
    db: Session,
    query: str,
    params: PageParams,
    *,
    entity_types: list[str] | None = None,
    tags: list[str] | None = None,
) -> Page[SearchDocument]:
    """Run a keyword search, optionally narrowed by kind and by tag."""

    tokens = tokenize(query)
    tag_tokens = [token for tag in tags or [] for token in tokenize(tag)]
    if not tokens and not tag_tokens:
        # An empty query returns nothing rather than the whole index; a blank
        # search box should not read as "show me everything".
        return Page.create(items=[], total=0, params=params)
    return SearchRepository(db).search(
        tokens, params, entity_types=entity_types, tags=tag_tokens
    )
