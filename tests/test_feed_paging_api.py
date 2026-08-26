"""Paging and ordering the feed over the API."""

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
    cook_id = client.post(
        "/api/cooks", headers=_auth(token), json={"title": title}
    ).json()["id"]
    client.patch(f"/api/cooks/{cook_id}", headers=_auth(token), json={"is_public": True})
    return cook_id


@pytest.fixture()
def followed_baker(client):
    baker = _register(client, "baker")
    baker_id = _me(client, baker)
    reader = _register(client, "reader")
    client.post(f"/api/users/{baker_id}/follow", headers=_auth(reader))
    return baker, reader


def _titles(payload):
    return [item["title"] for item in payload["items"]]


def test_a_slice_reports_no_total_only_a_cursor(client, followed_baker):
    baker, reader = followed_baker
    _public_cook(client, baker, "One")

    payload = client.get("/api/feed", headers=_auth(reader)).json()

    assert "total" not in payload
    assert payload["sort"] == "recent"
    assert payload["next_cursor"] is None


def test_the_cursor_walks_the_whole_feed_without_repeats(client, followed_baker):
    baker, reader = followed_baker
    for index in range(5):
        _public_cook(client, baker, f"Cook {index}")

    seen = []
    cursor = None
    for _ in range(5):
        params = {"size": 2}
        if cursor:
            params["cursor"] = cursor
        payload = client.get("/api/feed", headers=_auth(reader), params=params).json()
        seen.extend(_titles(payload))
        cursor = payload["next_cursor"]
        if cursor is None:
            break

    assert seen == ["Cook 4", "Cook 3", "Cook 2", "Cook 1", "Cook 0"]
    assert len(seen) == len(set(seen))
    assert cursor is None


def test_a_cook_logged_mid_read_does_not_repeat_an_earlier_one(client, followed_baker):
    """The failure offset paging has and keyset paging does not."""

    baker, reader = followed_baker
    for index in range(4):
        _public_cook(client, baker, f"Cook {index}")

    first = client.get("/api/feed", headers=_auth(reader), params={"size": 2}).json()
    _public_cook(client, baker, "Logged while reading")
    second = client.get(
        "/api/feed",
        headers=_auth(reader),
        params={"size": 2, "cursor": first["next_cursor"]},
    ).json()

    assert set(_titles(first)) & set(_titles(second)) == set()


def test_an_unreadable_cursor_shows_the_first_page(client, followed_baker):
    baker, reader = followed_baker
    _public_cook(client, baker, "Only one")

    payload = client.get(
        "/api/feed", headers=_auth(reader), params={"cursor": "rubbish$$$"}
    ).json()

    assert _titles(payload) == ["Only one"]


def test_ranking_lifts_a_reviewed_cook_above_an_ignored_one(client, followed_baker):
    baker, reader = followed_baker
    _public_cook(client, baker, "Ignored")
    reviewed = _public_cook(client, baker, "Reviewed")

    critic = _register(client, "critic")
    client.post(
        f"/api/cooks/{reviewed}/reviews",
        headers=_auth(critic),
        json={"rating": 5, "comment": "Superb"},
    )

    top = _titles(client.get("/api/feed", headers=_auth(reader), params={"sort": "top"}).json())
    recent = _titles(client.get("/api/feed", headers=_auth(reader)).json())

    assert top[0] == "Reviewed"
    # Recency order is unchanged: ranking is a different view, not a rewrite.
    assert recent == ["Reviewed", "Ignored"]


def test_hidden_reviews_do_not_lift_an_item(client, followed_baker, db_session):
    from app.models.review import Review

    baker, reader = followed_baker
    plain = _public_cook(client, baker, "Plain")
    _public_cook(client, baker, "Brigaded")

    critic = _register(client, "critic")
    review_id = client.post(
        f"/api/cooks/{plain}/reviews", headers=_auth(critic), json={"rating": 5}
    ).json()["id"]
    db_session.get(Review, review_id).is_hidden = True
    db_session.commit()

    top = _titles(
        client.get("/api/feed", headers=_auth(reader), params={"sort": "top"}).json()
    )

    assert top[0] == "Brigaded"


def test_ranked_pages_walk_forward_without_repeats(client, followed_baker):
    baker, reader = followed_baker
    for index in range(5):
        _public_cook(client, baker, f"Cook {index}")

    first = client.get(
        "/api/feed", headers=_auth(reader), params={"sort": "top", "size": 2}
    ).json()
    second = client.get(
        "/api/feed",
        headers=_auth(reader),
        params={"sort": "top", "size": 2, "cursor": first["next_cursor"]},
    ).json()

    assert len(_titles(first)) == 2
    assert set(_titles(first)) & set(_titles(second)) == set()
    assert second["sort"] == "top"


def test_an_unknown_sort_falls_back_to_recency(client, followed_baker):
    baker, reader = followed_baker
    _public_cook(client, baker, "Only one")

    payload = client.get(
        "/api/feed", headers=_auth(reader), params={"sort": "sideways"}
    ).json()

    assert payload["sort"] == "recent"
    assert _titles(payload) == ["Only one"]


def test_ranking_still_excludes_private_cooks(client, followed_baker):
    baker, reader = followed_baker
    client.post("/api/cooks", headers=_auth(baker), json={"title": "Private"})

    payload = client.get(
        "/api/feed", headers=_auth(reader), params={"sort": "top"}
    ).json()

    assert payload["items"] == []


def test_a_cursor_with_an_unparseable_timestamp_restarts(client, followed_baker):
    from app.core.pagination import encode_cursor

    baker, reader = followed_baker
    _public_cook(client, baker, "Only one")

    payload = client.get(
        "/api/feed",
        headers=_auth(reader),
        params={"cursor": encode_cursor("not-a-timestamp", 3)},
    ).json()

    assert _titles(payload) == ["Only one"]
