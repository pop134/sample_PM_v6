"""Following people, and the feed that follows from it."""

import pytest


def _register(client, username):
    client.cookies.clear()
    client.post(
        "/register",
        data={
            "email": f"{username}@example.com",
            "username": username,
            "password": "strong-pass-1",
        },
    )
    return client.cookies.get("session")


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _me(client, token):
    return client.get("/api/auth/me", headers=_auth(token)).json()["id"]


def _public_cook(client, token, title):
    cook_id = client.post("/api/cooks", headers=_auth(token), json={"title": title}).json()["id"]
    client.patch(f"/api/cooks/{cook_id}", headers=_auth(token), json={"is_public": True})
    return cook_id


@pytest.fixture()
def two_people(client):
    baker = _register(client, "baker")
    baker_id = _me(client, baker)
    reader = _register(client, "reader")
    reader_id = _me(client, reader)
    return {"baker": (baker, baker_id), "reader": (reader, reader_id)}


def test_following_reports_the_new_state(client, two_people):
    reader, _ = two_people["reader"]
    _, baker_id = two_people["baker"]

    response = client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    assert response.status_code == 200
    assert response.json() == {
        "user_id": baker_id,
        "following": True,
        "followers": 1,
        "following_count": 0,
    }


def test_following_twice_is_a_no_op(client, two_people):
    reader, _ = two_people["reader"]
    _, baker_id = two_people["baker"]

    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))
    second = client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    assert second.status_code == 200
    assert second.json()["followers"] == 1


def test_unfollowing_reverses_it_and_is_safe_to_repeat(client, two_people):
    reader, _ = two_people["reader"]
    _, baker_id = two_people["baker"]
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    first = client.delete(f"/api/users/{baker_id}/follow", headers=_auth(reader))
    second = client.delete(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    assert first.json()["following"] is False
    assert first.json()["followers"] == 0
    assert second.status_code == 200


def test_following_yourself_is_refused(client, two_people):
    reader, reader_id = two_people["reader"]

    response = client.post(f"/api/users/{reader_id}/follow", headers=_auth(reader))

    assert response.status_code == 422


def test_following_somebody_who_does_not_exist(client, two_people):
    reader, _ = two_people["reader"]

    assert client.post("/api/users/9999/follow", headers=_auth(reader)).status_code == 404


def test_following_requires_an_account(client, two_people):
    _, baker_id = two_people["baker"]

    assert client.post(f"/api/users/{baker_id}/follow").status_code == 401


def test_follower_and_following_listings(client, two_people):
    reader, reader_id = two_people["reader"]
    _, baker_id = two_people["baker"]
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    followers = client.get(f"/api/users/{baker_id}/followers").json()
    following = client.get(f"/api/users/{reader_id}/following").json()

    assert [p["username"] for p in followers["items"]] == ["reader"]
    assert [p["username"] for p in following["items"]] == ["baker"]


def test_feed_carries_public_cooks_by_followed_people(client, two_people):
    baker, baker_id = two_people["baker"]
    reader, _ = two_people["reader"]
    _public_cook(client, baker, "Sourdough")
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    feed = client.get("/api/feed", headers=_auth(reader)).json()

    assert [item["title"] for item in feed["items"]] == ["Sourdough"]
    assert feed["items"][0]["cook_username"] == "baker"


def test_feed_excludes_private_cooks_of_people_you_follow(client, two_people):
    baker, baker_id = two_people["baker"]
    reader, _ = two_people["reader"]
    client.post("/api/cooks", headers=_auth(baker), json={"title": "Private loaf"})
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    feed = client.get("/api/feed", headers=_auth(reader)).json()

    assert feed["items"] == []


def test_feed_excludes_people_you_do_not_follow(client, two_people):
    baker, _ = two_people["baker"]
    reader, _ = two_people["reader"]
    _public_cook(client, baker, "Sourdough")

    feed = client.get("/api/feed", headers=_auth(reader)).json()

    assert feed["items"] == []


def test_unfollowing_empties_the_feed_again(client, two_people):
    baker, baker_id = two_people["baker"]
    reader, _ = two_people["reader"]
    _public_cook(client, baker, "Sourdough")
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    client.delete(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    assert client.get("/api/feed", headers=_auth(reader)).json()["items"] == []


def test_feed_is_newest_first(client, two_people):
    baker, baker_id = two_people["baker"]
    reader, _ = two_people["reader"]
    _public_cook(client, baker, "First")
    _public_cook(client, baker, "Second")
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    titles = [i["title"] for i in client.get("/api/feed", headers=_auth(reader)).json()["items"]]

    assert titles == ["Second", "First"]


def test_feed_requires_an_account(client):
    assert client.get("/api/feed").status_code == 401


def test_suggestions_exclude_you_and_the_people_you_follow(client, two_people):
    reader, _ = two_people["reader"]
    _, baker_id = two_people["baker"]

    before = client.get("/api/discover/people", headers=_auth(reader)).json()
    assert [p["username"] for p in before] == ["baker"]

    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))
    after = client.get("/api/discover/people", headers=_auth(reader)).json()
    assert after == []


def test_suggestions_put_the_most_followed_first(client, two_people):
    reader, _ = two_people["reader"]
    _, baker_id = two_people["baker"]
    quiet = _register(client, "quiet")
    _me(client, quiet)
    fan = _register(client, "fan")
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(fan))

    names = [p["username"] for p in client.get("/api/discover/people", headers=_auth(reader)).json()]

    assert names[0] == "baker"
    assert set(names) == {"baker", "quiet", "fan"}


def test_deleting_an_account_removes_its_follows(client, two_people, db_session):
    from app.models.follow import Follow
    from app.models.user import User

    reader, reader_id = two_people["reader"]
    _, baker_id = two_people["baker"]
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))

    db_session.delete(db_session.get(User, reader_id))
    db_session.commit()

    assert db_session.query(Follow).count() == 0
