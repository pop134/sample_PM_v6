"""The cook page as other people see it: photos, notes, ratings and reviews."""


def _login(client, username):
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


def _public_cook(client, notes="Crumb was perfect."):
    """Create a finished, public cook owned by 'baker'."""

    token = _login(client, "baker")
    cook_id = client.post(
        "/api/cooks", headers=_auth(token), json={"title": "Sourdough"}
    ).json()["id"]
    client.patch(
        f"/api/cooks/{cook_id}",
        headers=_auth(token),
        json={"notes": notes, "is_public": True},
    )
    return token, cook_id


def _review(client, username, cook_id, rating, comment):
    token = _login(client, username)
    return client.post(
        f"/api/cooks/{cook_id}/reviews",
        headers=_auth(token),
        json={"rating": rating, "comment": comment},
    )


def test_public_cook_page_is_readable_by_a_stranger(client):
    _, cook_id = _public_cook(client)
    client.cookies.clear()

    response = client.get(f"/cooks/{cook_id}")

    assert response.status_code == 200
    assert "Sourdough" in response.text
    assert "Crumb was perfect." in response.text
    assert "baker" in response.text


def test_public_cook_page_hides_owner_controls_from_others(client):
    _, cook_id = _public_cook(client)
    client.cookies.clear()

    body = client.get(f"/cooks/{cook_id}").text

    assert f"/cooks/{cook_id}/edit" not in body
    assert "Mark finished" not in body


def test_owner_still_sees_their_own_controls(client):
    _, cook_id = _public_cook(client)

    body = client.get(f"/cooks/{cook_id}").text

    assert f"/cooks/{cook_id}/edit" in body


def test_private_cook_is_not_found_for_a_stranger(client):
    token = _login(client, "baker")
    cook_id = client.post(
        "/api/cooks", headers=_auth(token), json={"title": "Secret loaf"}
    ).json()["id"]
    client.cookies.clear()

    response = client.get(f"/cooks/{cook_id}")

    assert response.status_code == 404
    assert "Secret loaf" not in response.text


def test_page_shows_the_average_rating_and_each_review(client):
    _, cook_id = _public_cook(client)
    _review(client, "taster", cook_id, 4, "Lovely crust")
    _review(client, "critic", cook_id, 2, "Rather dense")
    client.cookies.clear()

    body = client.get(f"/cooks/{cook_id}").text

    assert "3.0 from 2 reviews" in body
    assert "Lovely crust" in body
    assert "Rather dense" in body
    assert "taster" in body and "critic" in body


def test_page_says_so_when_there_are_no_reviews(client):
    _, cook_id = _public_cook(client)
    client.cookies.clear()

    assert "No reviews yet." in client.get(f"/cooks/{cook_id}").text


def test_hidden_reviews_neither_appear_nor_count(client, db_session):
    from app.models.review import Review

    _, cook_id = _public_cook(client)
    _review(client, "taster", cook_id, 5, "Kept comment")
    hidden_id = _review(client, "troll", cook_id, 1, "Abusive comment").json()["id"]

    db_session.get(Review, hidden_id).is_hidden = True
    db_session.commit()

    client.cookies.clear()
    body = client.get(f"/cooks/{cook_id}").text

    assert "Abusive comment" not in body
    assert "5.0 from 1 review" in body
