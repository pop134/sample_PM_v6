"""The search screen: query box, kind and tag filters."""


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


def test_the_empty_screen_prompts_rather_than_showing_nothing_matched(client):
    body = client.get("/search").text

    assert "Type something to search" in body
    assert "Nothing matched" not in body


def test_search_is_reachable_without_an_account(client):
    token = _login(client)
    _recipe(client, token)
    client.cookies.clear()

    body = client.get("/search", params={"q": "tomato"}).text

    assert "Tomato soup" in body


def test_a_recipe_hit_links_to_the_recipe(client):
    token = _login(client)
    created = _recipe(client, token)

    body = client.get("/search", params={"q": "tomato"}).text

    assert f'href="/recipes/{created["id"]}"' in body


def test_a_miss_says_so_and_suggests_what_to_change(client):
    token = _login(client)
    _recipe(client, token)

    body = client.get("/search", params={"q": "wellington"}).text

    assert "Nothing matched" in body


def test_the_query_is_kept_in_the_box(client):
    body = client.get("/search", params={"q": "tomato"}).text

    assert 'value="tomato"' in body


def test_the_kind_filter_narrows_and_stays_ticked(client):
    token = _login(client, "soupfan")
    _recipe(client, token)

    body = client.get("/search", params={"q": "soup", "type": "user"}).text

    assert "soupfan" in body
    assert "Tomato soup" not in body
    assert 'value="user"' in body and "checked" in body


def test_leaving_every_kind_unticked_searches_everything(client):
    token = _login(client, "soupfan")
    _recipe(client, token)

    body = client.get("/search", params={"q": "soup"}).text

    assert "Tomato soup" in body
    assert "soupfan" in body


def test_the_tag_filter_requires_every_tag_listed(client):
    token = _login(client)
    _recipe(client, token)
    _recipe(client, token, title="Quick toast", tags=["quick"])

    both = client.get("/search", params={"q": "tomato", "tag": "vegetarian,soup"}).text
    missing = client.get("/search", params={"q": "tomato", "tag": "vegetarian,quick"}).text

    assert "Tomato soup" in both
    assert "Nothing matched" in missing


def test_the_tag_filter_is_kept_in_its_box(client):
    body = client.get("/search", params={"q": "x", "tag": "vegetarian"}).text

    assert 'value="vegetarian"' in body


def test_a_tag_hit_links_back_into_a_filtered_search(client):
    token = _login(client)
    _recipe(client, token)

    body = client.get("/search", params={"q": "vegetarian", "type": "tag"}).text

    assert "/search?q=vegetarian&amp;type=tag" in body


def test_drafts_never_appear(client):
    token = _login(client)
    _recipe(client, token, is_published=False)

    assert "Nothing matched" in client.get("/search", params={"q": "tomato"}).text


def test_page_links_carry_the_query_and_filters(client):
    token = _login(client)
    for index in range(25):
        _recipe(client, token, title=f"Tomato dish {index}", tags=[])

    body = client.get("/search", params={"q": "tomato", "type": "recipe"}).text

    assert "q=tomato" in body
    assert "type=recipe" in body
    assert "page=2" in body


def test_an_unknown_kind_filter_widens_rather_than_failing(client):
    token = _login(client)
    _recipe(client, token)

    response = client.get("/search", params={"q": "tomato", "type": "nonsense"})

    assert response.status_code == 200
    assert "Tomato soup" in response.text


def test_search_is_in_the_site_navigation(client):
    assert 'href="/search"' in client.get("/").text
