import pytest
from sqlalchemy.exc import IntegrityError

from app.core.pagination import resolve_page_params
from app.core.security import hash_password
from app.models import CookLog, Review, User
from app.repositories.review import ReviewRepository


def _user(db_session, username):
    u = User(email=f"{username}@example.com", username=username, password_hash=hash_password("strong-pass-1"))
    db_session.add(u); db_session.commit(); db_session.refresh(u)
    return u


def _cook(db_session, owner):
    c = CookLog(user_id=owner.id, title="Cook", is_public=True)
    db_session.add(c); db_session.commit(); db_session.refresh(c)
    return c


def test_review_persist(db_session):
    author = _user(db_session, "author"); reviewer = _user(db_session, "rev")
    cook = _cook(db_session, author)
    r = Review(cook_log_id=cook.id, reviewer_id=reviewer.id, rating=4, comment="Nice")
    db_session.add(r); db_session.commit(); db_session.refresh(r)
    assert r.id is not None
    assert r.reviewer.username == "rev"
    assert r.created_at is not None


def test_one_review_per_reviewer(db_session):
    author = _user(db_session, "author"); reviewer = _user(db_session, "rev")
    cook = _cook(db_session, author)
    db_session.add(Review(cook_log_id=cook.id, reviewer_id=reviewer.id, rating=4)); db_session.commit()
    db_session.add(Review(cook_log_id=cook.id, reviewer_id=reviewer.id, rating=2))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_repo_lookup_and_list(db_session):
    author = _user(db_session, "author")
    cook = _cook(db_session, author)
    r1 = _user(db_session, "r1"); r2 = _user(db_session, "r2")
    db_session.add(Review(cook_log_id=cook.id, reviewer_id=r1.id, rating=5))
    db_session.add(Review(cook_log_id=cook.id, reviewer_id=r2.id, rating=3))
    db_session.commit()
    repo = ReviewRepository(db_session)
    assert repo.get_by_cook_and_reviewer(cook.id, r1.id) is not None
    page = repo.list_for_cook(cook.id, resolve_page_params())
    assert page.total == 2


def test_deleting_cook_cascades_reviews(db_session):
    author = _user(db_session, "author"); reviewer = _user(db_session, "rev")
    cook = _cook(db_session, author)
    db_session.add(Review(cook_log_id=cook.id, reviewer_id=reviewer.id, rating=4)); db_session.commit()
    db_session.delete(cook); db_session.commit()
    assert db_session.query(Review).count() == 0
