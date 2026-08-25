"""Keeping the search index in step with the things it indexes."""


def _login(client, username="cook"):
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


def _recipe(client, token, **overrides):
    payload = {
        "title": "Tomato soup",
        "description": "Warming and simple.",
        "servings": 4,
        "is_published": True,
        "ingredients": [{"name": "Ripe tomatoes", "quantity": 800, "unit": "g"}],
        "steps": [{"instruction": "Simmer"}],
        "tags": ["vegetarian", "soup"],
    }
    payload.update(overrides)
    return client.post("/api/recipes", headers=_auth(token), json=payload).json()


def _titles(client, **params):
    response = client.get("/api/search", params=params)
    assert response.status_code == 200
    return [hit["title"] for hit in response.json()["items"]]


def test_a_published_recipe_is_findable_by_title(client):
    token = _login(client)
    _recipe(client, token)

    assert "Tomato soup" in _titles(client, q="tomato")


def test_a_recipe_is_findable_by_an_ingredient_its_title_never_mentions(client):
    token = _login(client)
    _recipe(client, token, title="Nonna's red pot", description=None)

    assert "Nonna's red pot" in _titles(client, q="tomatoes")


def test_a_draft_is_not_in_the_index(client):
    token = _login(client)
    _recipe(client, token, is_published=False)

    assert _titles(client, q="tomato") == []


def test_publishing_a_draft_adds_it_and_unpublishing_removes_it(client):
    token = _login(client)
    created = _recipe(client, token, is_published=False)
    body = {
        "title": "Tomato soup",
        "description": None,
        "servings": 4,
        "is_published": True,
        "ingredients": [],
        "steps": [],
        "tags": [],
    }

    client.put(f"/api/recipes/{created['id']}", headers=_auth(token), json=body)
    assert "Tomato soup" in _titles(client, q="tomato")

    client.put(
        f"/api/recipes/{created['id']}",
        headers=_auth(token),
        json={**body, "is_published": False},
    )
    assert _titles(client, q="tomato") == []


def test_deleting_a_recipe_removes_it_from_the_index(client):
    token = _login(client)
    created = _recipe(client, token)

    client.delete(f"/api/recipes/{created['id']}", headers=_auth(token))

    assert _titles(client, q="tomato") == []


def test_people_are_indexed_on_registration(client):
    _login(client, "rosa")

    assert "rosa" in _titles(client, q="rosa")


def test_email_addresses_are_not_searchable(client):
    _login(client, "rosa")

    assert _titles(client, q="rosa@example.com") == []


def test_editing_a_profile_updates_the_index(client):
    token = _login(client, "rosa")

    client.patch(
        "/api/me/profile", headers=_auth(token), json={"bio": "Neapolitan baker"}
    )

    assert "rosa" in _titles(client, q="neapolitan")


def test_tags_are_searchable_in_their_own_right(client):
    token = _login(client)
    _recipe(client, token)

    assert "vegetarian" in _titles(client, q="vegetarian", type=["tag"])


def test_extra_words_narrow_the_result(client):
    token = _login(client)
    _recipe(client, token)
    _recipe(client, token, title="Tomato salad", tags=[])

    assert sorted(_titles(client, q="tomato", type=["recipe"])) == [
        "Tomato salad",
        "Tomato soup",
    ]
    assert _titles(client, q="tomato soup", type=["recipe"]) == ["Tomato soup"]


def test_a_token_does_not_match_inside_a_longer_word(client):
    token = _login(client)
    _recipe(client, token, title="Aubergine bake", tags=[])

    assert _titles(client, q="auberg", type=["recipe"]) == []


def test_filtering_by_kind_and_by_tag(client):
    token = _login(client, "soupfan")
    _recipe(client, token)

    assert _titles(client, q="soup", type=["user"]) == []
    assert "Tomato soup" in _titles(client, q="soup", type=["recipe"])
    assert "Tomato soup" in _titles(client, q="tomato", tag=["vegetarian"])
    assert _titles(client, q="tomato", tag=["dessert"]) == []


def test_an_unknown_kind_filter_is_ignored_rather_than_failing(client):
    token = _login(client)
    _recipe(client, token)

    assert "Tomato soup" in _titles(client, q="tomato", type=["nonsense"])


def test_a_blank_query_returns_nothing(client):
    token = _login(client)
    _recipe(client, token)

    assert _titles(client, q="") == []
    assert _titles(client, q="   the of and   ") == []


def test_rebuild_reindexes_everything(client, db_session):
    from app.models.search import SearchDocument
    from app.services import search as search_service

    token = _login(client)
    _recipe(client, token)
    for document in db_session.query(SearchDocument).all():
        db_session.delete(document)
    db_session.commit()

    count = search_service.rebuild(db_session)

    assert count > 0
    assert "Tomato soup" in _titles(client, q="tomato")
