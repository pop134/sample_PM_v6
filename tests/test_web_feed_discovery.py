"""The activity feed, person pages, and following from the browser."""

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


def _sign_in(client, username):
    """Sign an existing account back in (registering again would be a conflict)."""

    client.cookies.clear()
    client.post(
        "/login",
        data={"identifier": username, "password": "strong-pass-1"},
    )
    assert client.cookies.get("session")


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _me(client, token):
    return client.get("/api/auth/me", headers=_auth(token)).json()["id"]


def _public_cook(client, token, title, notes=None):
    cook_id = client.post(
        "/api/cooks", headers=_auth(token), json={"title": title}
    ).json()["id"]
    body = {"is_public": True}
    if notes:
        body["notes"] = notes
    client.patch(f"/api/cooks/{cook_id}", headers=_auth(token), json=body)
    return cook_id


@pytest.fixture()
def baker_and_reader(client):
    baker = _register(client, "baker")
    baker_id = _me(client, baker)
    reader = _register(client, "reader")
    return baker, baker_id, reader


def test_the_feed_requires_signing_in(client):
    response = client.get("/feed", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login?next=/feed"


def test_a_cold_feed_explains_itself_and_offers_people(client, baker_and_reader):
    _, _, reader = baker_and_reader

    body = client.get("/feed").text

    assert "Your feed fills up as you follow other cooks." in body
    assert "Cooks to follow" in body
    assert "baker" in body


def test_following_from_the_feed_fills_it(client, baker_and_reader):
    baker, baker_id, reader = baker_and_reader
    _public_cook(client, baker, "Sourdough", notes="Crumb was perfect.")
    _sign_in(client, "reader")

    follow = client.post(
        f"/users/{baker_id}/follow", data={"back": "/feed"}, follow_redirects=False
    )

    assert follow.status_code == 303
    assert follow.headers["location"] == "/feed"
    body = client.get("/feed").text
    assert "Sourdough" in body
    assert "Crumb was perfect." in body


def test_following_someone_silent_says_so_rather_than_nothing(client, baker_and_reader):
    baker, baker_id, reader = baker_and_reader
    _sign_in(client, "reader")
    client.post(f"/users/{baker_id}/follow", data={"back": "/feed"})

    body = client.get("/feed").text

    assert "Nobody you follow has shared a cook yet." in body


def test_the_feed_excludes_private_cooks(client, baker_and_reader):
    baker, baker_id, reader = baker_and_reader
    client.post("/api/cooks", headers=_auth(baker), json={"title": "Private loaf"})
    _sign_in(client, "reader")
    client.post(f"/users/{baker_id}/follow", data={"back": "/feed"})

    assert "Private loaf" not in client.get("/feed").text


def test_the_popular_view_is_reachable_and_marked(client, baker_and_reader):
    baker, baker_id, reader = baker_and_reader
    _public_cook(client, baker, "Sourdough")
    _sign_in(client, "reader")
    client.post(f"/users/{baker_id}/follow", data={"back": "/feed"})

    body = client.get("/feed", params={"sort": "top"}).text

    assert "Sourdough" in body
    assert 'href="/feed?sort=top" class="is-current"' in body


def test_the_more_link_appears_only_when_there_is_more(client, baker_and_reader):
    baker, baker_id, reader = baker_and_reader
    _public_cook(client, baker, "Only one")
    _sign_in(client, "reader")
    client.post(f"/users/{baker_id}/follow", data={"back": "/feed"})

    assert "cursor=" not in client.get("/feed").text

    for index in range(13):
        _public_cook(client, baker, f"Cook {index}")
    _sign_in(client, "reader")
    client.post(f"/users/{baker_id}/follow", data={"back": "/feed"})
    assert "cursor=" in client.get("/feed").text


def test_a_person_page_shows_their_shared_cooks_only(client, baker_and_reader):
    baker, baker_id, _ = baker_and_reader
    _public_cook(client, baker, "Shared loaf")
    client.post("/api/cooks", headers=_auth(baker), json={"title": "Private loaf"})
    client.cookies.clear()

    body = client.get(f"/users/{baker_id}").text

    assert "Shared loaf" in body
    assert "Private loaf" not in body


def test_a_person_page_shows_follower_counts_and_their_rating(client, baker_and_reader):
    baker, baker_id, reader = baker_and_reader
    cook_id = _public_cook(client, baker, "Sourdough")
    critic = _register(client, "critic")
    client.post(
        f"/api/cooks/{cook_id}/reviews", headers=_auth(critic), json={"rating": 4}
    )
    client.post(f"/users/{baker_id}/follow", data={"back": "/feed"})

    body = client.get(f"/users/{baker_id}").text

    assert "1 follower" in body
    assert "4.0 from 1 review" in body


def test_the_follow_button_toggles_on_the_person_page(client, baker_and_reader):
    baker, baker_id, reader = baker_and_reader
    _sign_in(client, "reader")

    assert f'action="/users/{baker_id}/follow"' in client.get(f"/users/{baker_id}").text

    client.post(f"/users/{baker_id}/follow", data={"back": f"/users/{baker_id}"})
    after = client.get(f"/users/{baker_id}").text

    assert f'action="/users/{baker_id}/unfollow"' in after
    assert "Following" in after


def test_unfollowing_returns_you_where_you_were(client, baker_and_reader):
    baker, baker_id, reader = baker_and_reader
    _sign_in(client, "reader")
    client.post(f"/users/{baker_id}/follow", data={"back": f"/users/{baker_id}"})

    response = client.post(
        f"/users/{baker_id}/unfollow",
        data={"back": f"/users/{baker_id}"},
        follow_redirects=False,
    )

    assert response.headers["location"] == f"/users/{baker_id}"


def test_your_own_page_offers_no_follow_button(client, baker_and_reader):
    baker, baker_id, _ = baker_and_reader
    _sign_in(client, "baker")

    body = client.get(f"/users/{baker_id}").text

    assert f'action="/users/{baker_id}/follow"' not in body


def test_an_offsite_return_address_is_ignored(client, baker_and_reader):
    """The back field is user input; it must not become an open redirect."""

    baker, baker_id, reader = baker_and_reader
    _sign_in(client, "reader")

    response = client.post(
        f"/users/{baker_id}/follow",
        data={"back": "https://example.com/phish"},
        follow_redirects=False,
    )

    assert response.headers["location"] == f"/users/{baker_id}"

    protocol_relative = client.post(
        f"/users/{baker_id}/unfollow",
        data={"back": "//example.com/phish"},
        follow_redirects=False,
    )
    assert protocol_relative.headers["location"] == f"/users/{baker_id}"


def test_following_anonymously_sends_you_to_sign_in(client, baker_and_reader):
    _, baker_id, _ = baker_and_reader
    client.cookies.clear()

    response = client.post(
        f"/users/{baker_id}/follow", data={"back": "/feed"}, follow_redirects=False
    )

    assert response.headers["location"] == f"/login?next=/users/{baker_id}"


def test_an_unknown_person_is_not_found(client):
    _register(client, "reader")

    assert client.get("/users/9999").status_code == 404


def test_search_results_now_link_to_a_person(client, baker_and_reader):
    _, baker_id, _ = baker_and_reader

    body = client.get("/search", params={"q": "baker", "type": "user"}).text

    assert f'href="/users/{baker_id}"' in body


def test_the_feed_is_in_the_navigation_when_signed_in(client, baker_and_reader):
    _sign_in(client, "reader")

    assert 'href="/feed"' in client.get("/").text
    client.cookies.clear()
    assert 'href="/feed"' not in client.get("/").text
