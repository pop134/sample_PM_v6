"""Data-access layer wrapping the ORM.

Concrete repositories build on the generic :class:`~app.repositories.base.Repository`.
"""

from app.repositories.base import Repository
from app.repositories.cook_log import CookLogRepository
from app.repositories.media import MediaRepository
from app.repositories.recipe import RecipeRepository, TagRepository
from app.repositories.report import ReportRepository
from app.repositories.review import ReviewRepository
from app.repositories.session import SessionRepository
from app.repositories.user import UserRepository

__all__ = [
    "Repository",
    "UserRepository",
    "SessionRepository",
    "RecipeRepository",
    "TagRepository",
    "MediaRepository",
    "CookLogRepository",
    "ReviewRepository",
    "ReportRepository",
]
