def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _create(client, token, **o):
    payload = {
        "title": "Soup", "description": "Warm", "servings": 2, "is_published": True,
        "ingredients": [{"name": "Water", "quantity": 1, "unit": "l"}],
        "steps": [{"instruction": "Boil", "duration_seconds": 300}],
        "tags": [],
    }
    payload.update(o)
    return client.post("/api/recipes", headers={"Authorization": f"Bearer {token}"}, json=payload).json()["id"]


def test_edit_form_prefilled(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.get(f"/recipes/{rid}/edit")
    assert resp.status_code == 200
    assert "Soup" in resp.text
    assert "Water | 1 | l" in resp.text
    assert "Boil @5" in resp.text


def test_edit_saves_changes(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.post(f"/recipes/{rid}/edit", data={
        "title": "Better Soup", "description": "Hot", "servings": "3",
        "ingredients": "Stock | 2 | l", "steps": "Simmer @20", "is_published": "true",
    }, follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == f"/recipes/{rid}"
    detail = client.get(f"/recipes/{rid}")
    assert "Better Soup" in detail.text
    assert "Stock" in detail.text


def test_edit_requires_login(client):
    resp = client.get("/recipes/1/edit", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_cannot_edit_others_recipe(client):
    author = _login(client, "author")
    rid = _create(client, author)
    client.cookies.clear()
    _login(client, "other")
    assert client.get(f"/recipes/{rid}/edit").status_code == 404
