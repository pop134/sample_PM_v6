def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _create(client, token, **o):
    payload = {
        "title": "Tomato Pasta", "description": "Quick dinner", "servings": 2, "is_published": True,
        "ingredients": [{"name": "Pasta", "quantity": 200, "unit": "g"}],
        "steps": [{"instruction": "Boil pasta", "duration_seconds": 600}],
        "tags": ["dinner"],
    }
    payload.update(o)
    return client.post("/api/recipes", headers={"Authorization": f"Bearer {token}"}, json=payload).json()["id"]


def test_detail_shows_recipe(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.get(f"/recipes/{rid}")
    assert resp.status_code == 200
    assert "Tomato Pasta" in resp.text
    assert "Pasta" in resp.text
    assert "Boil pasta" in resp.text
    assert "dinner" in resp.text
    assert "Start cooking" in resp.text


def test_owner_sees_edit_link(client):
    token = _login(client)
    rid = _create(client, token)
    assert "/recipes/%d/edit" % rid in client.get(f"/recipes/{rid}").text


def test_missing_recipe_returns_404_page(client):
    resp = client.get("/recipes/9999")
    assert resp.status_code == 404
    assert "could not be found" in resp.text


def test_draft_hidden_from_anonymous(client):
    token = _login(client)
    rid = _create(client, token, is_published=False)
    client.cookies.clear()
    resp = client.get(f"/recipes/{rid}")
    assert resp.status_code == 404
