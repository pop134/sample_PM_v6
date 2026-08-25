def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _create(client, token, title="Tomato Pasta", published=True):
    client.post("/api/recipes", headers={"Authorization": f"Bearer {token}"}, json={
        "title": title, "servings": 2, "is_published": published,
        "ingredients": [], "steps": [], "tags": [],
    })


def test_browse_empty(client):
    resp = client.get("/recipes")
    assert resp.status_code == 200
    assert "No published recipes yet" in resp.text


def test_browse_lists_published_only(client):
    token = _login(client)
    _create(client, token, title="Published One", published=True)
    _create(client, token, title="Secret Draft", published=False)
    resp = client.get("/recipes")
    assert "Published One" in resp.text
    assert "Secret Draft" not in resp.text


def test_new_recipe_link_only_when_logged_in(client):
    assert "New recipe" not in client.get("/recipes").text
    _login(client)
    assert "New recipe" in client.get("/recipes").text
