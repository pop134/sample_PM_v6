"""Data-access helpers for authentication sessions."""

from __future__ import annotations

from app.core.security import hash_token
from app.models.session import Session as SessionModel
from app.repositories.base import Repository


class SessionRepository(Repository[SessionModel]):
    model = SessionModel

    def get_by_token(self, raw_token: str) -> SessionModel | None:
        """Look up a session by its raw token via the stored fingerprint."""

        from sqlalchemy import select

        return self.session.scalar(
            select(SessionModel).where(
                SessionModel.token_hash == hash_token(raw_token)
            )
        )

    def list_active_for_user(self, user_id: int) -> list[SessionModel]:
        """Return the user's sessions that are not revoked or expired."""

        from sqlalchemy import select

        rows = self.session.scalars(
            select(SessionModel)
            .where(SessionModel.user_id == user_id)
            .order_by(SessionModel.created_at.desc())
        ).all()
        return [s for s in rows if s.is_active]
