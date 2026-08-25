from datetime import timedelta

from app.core.pagination import resolve_page_params
from app.core.security import hash_password
from app.models import CookLog, Recipe, User
from app.models.base import utcnow
from app.repositories.cook_log import CookLogRepository


def _user(db_session, username="cook"):
    u = User(email=f"{username}@example.com", username=username, password_hash=hash_password("strong-pass-1"))
    db_session.add(u); db_session.commit(); db_session.refresh(u)
    return u


def test_cook_log_defaults(db_session):
    user = _user(db_session)
    log = CookLog(user_id=user.id, title="Sunday roast")
    db_session.add(log); db_session.commit(); db_session.refresh(log)
    assert log.is_finished is False
    assert log.is_public is False
    assert log.started_at is not None
    assert log.display_title == "Sunday roast"


def test_display_title_falls_back_to_recipe(db_session):
    user = _user(db_session)
    recipe = Recipe(owner_id=user.id, title="Lasagne")
    db_session.add(recipe); db_session.commit(); db_session.refresh(recipe)
    log = CookLog(user_id=user.id, recipe_id=recipe.id)
    db_session.add(log); db_session.commit(); db_session.refresh(log)
    assert log.display_title == "Lasagne"


def test_deleting_recipe_keeps_log(db_session):
    user = _user(db_session)
    recipe = Recipe(owner_id=user.id, title="Temp")
    db_session.add(recipe); db_session.commit(); db_session.refresh(recipe)
    log = CookLog(user_id=user.id, recipe_id=recipe.id)
    db_session.add(log); db_session.commit()
    db_session.delete(recipe); db_session.commit(); db_session.refresh(log)
    assert log.recipe_id is None
    assert log.display_title == "Untitled cook"


def test_list_and_get_for_user(db_session):
    user = _user(db_session)
    other = _user(db_session, "other")
    for i in range(3):
        db_session.add(CookLog(user_id=user.id, title=f"c{i}", started_at=utcnow() + timedelta(minutes=i)))
    db_session.add(CookLog(user_id=other.id, title="theirs"))
    db_session.commit()
    repo = CookLogRepository(db_session)
    page = repo.list_for_user(user.id, resolve_page_params())
    assert page.total == 3
    # Newest started first.
    assert page.items[0].title == "c2"
    first = page.items[0]
    assert repo.get_for_user(first.id, user.id) is not None
    assert repo.get_for_user(first.id, other.id) is None
