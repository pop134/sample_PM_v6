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


def test_cook_summary_empty(db_session):
    author = _user(db_session, "a")
    cook = _cook(db_session, author)
    s = ReviewRepository(db_session).rating_summary_for_cook(cook.id)
    assert s.count == 0
    assert s.average == 0.0


def test_cook_summary_average(db_session):
    author = _user(db_session, "a")
    cook = _cook(db_session, author)
    for i, r in enumerate([5, 4, 3]):
        rv = _user(db_session, f"r{i}")
        db_session.add(Review(cook_log_id=cook.id, reviewer_id=rv.id, rating=r))
    db_session.commit()
    s = ReviewRepository(db_session).rating_summary_for_cook(cook.id)
    assert s.count == 3
    assert s.rounded == 4.0


def test_user_summary_across_cooks(db_session):
    author = _user(db_session, "chef")
    c1 = _cook(db_session, author); c2 = _cook(db_session, author)
    rv1 = _user(db_session, "r1"); rv2 = _user(db_session, "r2")
    db_session.add(Review(cook_log_id=c1.id, reviewer_id=rv1.id, rating=4))
    db_session.add(Review(cook_log_id=c2.id, reviewer_id=rv1.id, rating=2))
    db_session.add(Review(cook_log_id=c1.id, reviewer_id=rv2.id, rating=3))
    db_session.commit()
    s = ReviewRepository(db_session).rating_summary_for_user(author.id)
    assert s.count == 3
    assert s.rounded == 3.0
