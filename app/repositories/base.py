"""Generic repository base shared by every concrete repository.

The base implements the create/read/list/delete plumbing that is identical
across models, so concrete repositories only add the queries specific to their
entity.
"""

from __future__ import annotations

from typing import Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import Base
from app.core.pagination import Page, PageParams

ModelT = TypeVar("ModelT", bound=Base)


class Repository(Generic[ModelT]):
    """CRUD helpers over a single ORM model bound to a session."""

    model: type[ModelT]

    def __init__(self, session: Session):
        self.session = session

    def add(self, instance: ModelT, *, flush: bool = True) -> ModelT:
        self.session.add(instance)
        if flush:
            # Flush (not commit) so the caller controls the transaction while
            # still getting a populated primary key back.
            self.session.flush()
        return instance

    def get(self, entity_id: int) -> ModelT | None:
        return self.session.get(self.model, entity_id)

    def list(self, params: PageParams) -> Page[ModelT]:
        total = self.session.scalar(
            select(func.count()).select_from(self.model)
        )
        rows = (
            self.session.scalars(
                select(self.model)
                .order_by(self.model.id)
                .offset(params.offset)
                .limit(params.limit)
            )
            .all()
        )
        return Page.create(items=list(rows), total=total or 0, params=params)

    def delete(self, instance: ModelT, *, flush: bool = True) -> None:
        self.session.delete(instance)
        if flush:
            self.session.flush()
