"""Data access for the search index."""

from __future__ import annotations

from sqlalchemy import select

from app.core.pagination import Page, PageParams
from app.models.search import SearchDocument
from app.repositories.base import Repository


class SearchRepository(Repository[SearchDocument]):
    model = SearchDocument

    def get_document(self, entity_type: str, entity_id: int) -> SearchDocument | None:
        return self.session.scalar(
            select(SearchDocument).where(
                SearchDocument.entity_type == entity_type,
                SearchDocument.entity_id == entity_id,
            )
        )

    def search(
        self,
        tokens: list[str],
        params: PageParams,
        *,
        entity_types: list[str] | None = None,
        tags: list[str] | None = None,
    ) -> Page[SearchDocument]:
        """Return documents matching every token, and every tag if given.

        Tokens are combined with AND: adding a word narrows the result, which
        is what someone refining a search expects. Each token is anchored with
        surrounding spaces so ``egg`` does not match ``eggplant``.
        """

        conditions = []
        for token in tokens:
            conditions.append(SearchDocument.keywords.like(f"% {token} %"))
        for tag in tags or []:
            conditions.append(SearchDocument.tag_keywords.like(f"% {tag} %"))
        if entity_types:
            conditions.append(SearchDocument.entity_type.in_(entity_types))

        statement = select(SearchDocument)
        for condition in conditions:
            statement = statement.where(condition)

        total = len(self.session.scalars(statement).all())
        rows = self.session.scalars(
            statement.order_by(SearchDocument.entity_type, SearchDocument.title)
            .offset(params.offset)
            .limit(params.limit)
        ).all()
        return Page.create(items=list(rows), total=total, params=params)
