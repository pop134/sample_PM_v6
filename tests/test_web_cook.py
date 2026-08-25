def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _create(client, token):
    payload = {
        "title": "Bread", "servings": 1, "is_published": True, "ingredients": [], "tags": [],
        "steps": [{"instruction": "Mix dough"}, {"instruction": "Bake it", "duration_seconds": 1800}],
    }
    return client.post("/api/recipes", headers={"Authorization": f"Bearer {token}"}, json=payload).json()["id"]


def test_cook_requires_login(client):
    resp = client.get("/recipes/1/cook", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_cook_starts_and_shows_first_step(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.get(f"/recipes/{rid}/cook")
    assert resp.status_code == 200
    assert "Step 1 of 2" in resp.text
    assert "Mix dough" in resp.text


def test_advance_moves_to_next_step(client):
    token = _login(client)
    rid = _create(client, token)
    client.get(f"/recipes/{rid}/cook")
    resp = client.post(f"/recipes/{rid}/cook/advance", follow_redirects=True)
    assert "Bake it" in resp.text
    assert "30 min" in resp.text


def test_finish_shows_completion(client):
    token = _login(client)
    rid = _create(client, token)
    client.get(f"/recipes/{rid}/cook")
    resp = client.post(f"/recipes/{rid}/cook/finish", follow_redirects=True)
    assert "All done" in resp.text


def test_cook_unknown_recipe_404(client):
    _login(client)
    assert client.get("/recipes/9999/cook").status_code == 404
