"""ORM models.

Importing this package must register every model on ``Base.metadata`` so
``init_db`` can create the full schema. New model modules should be imported
here as they are added.
"""

from app.models.base import IntPrimaryKey, TimestampMixin, utcnow
from app.models.cook_log import CookLog
from app.models.cook_log_photo import CookLogPhoto
from app.models.cookmode import CookModeProgress
from app.models.follow import Follow
from app.models.media import MediaAsset
from app.models.recipe import Ingredient, Recipe, RecipeStep, Tag
from app.models.report import Report
from app.models.search import SearchDocument
from app.models.review import Review
from app.models.recipe_photo import RecipePhoto
from app.models.session import Session
from app.models.user import Profile, User

__all__ = [
    "IntPrimaryKey",
    "TimestampMixin",
    "utcnow",
    "User",
    "Profile",
    "Session",
    "Recipe",
    "Ingredient",
    "RecipeStep",
    "Tag",
    "CookModeProgress",
    "MediaAsset",
    "RecipePhoto",
    "CookLog",
    "CookLogPhoto",
    "Review",
    "Report",
    "SearchDocument",
    "Follow",
]
