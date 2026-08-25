def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _payload(**overrides):
    data = {
        "title": "Soup", "description": "Warm", "servings": 4, "is_published": True,
        "ingredients": [{"name": "Water", "quantity": 1, "unit": "l"}],
        "steps": [{"instruction": "Boil"}],
        "tags": ["easy"],
    }
    data.update(overrides)
    return data


def _create(client, token, **o):
    return client.post("/api/recipes", headers=_auth(token), json=_payload(**o)).json()["id"]


def test_update_replaces_fields_and_children(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.put(f"/api/recipes/{rid}", headers=_auth(token), json=_payload(
        title="Better Soup",
        ingredients=[{"name": "Stock", "quantity": 2, "unit": "l"}, {"name": "Salt", "quantity": None, "unit": None}],
        steps=[{"instruction": "Simmer", "duration_seconds": 1200}],
        tags=["hearty"],
    ))
    assert resp.status_code == 200
    body = resp.json()
    assert body["title"] == "Better Soup"
    assert [i["name"] for i in body["ingredients"]] == ["Stock", "Salt"]
    assert body["tags"] == ["hearty"]


def test_only_owner_can_update(client):
    author = _login(client, "author")
    rid = _create(client, author)
    other = _login(client, "other")
    resp = client.put(f"/api/recipes/{rid}", headers=_auth(other), json=_payload(title="Hijack"))
    assert resp.status_code == 403


def test_update_missing_recipe(client):
    token = _login(client)
    resp = client.put("/api/recipes/9999", headers=_auth(token), json=_payload())
    assert resp.status_code == 404


def test_delete_recipe(client):
    token = _login(client)
    rid = _create(client, token)
    assert client.delete(f"/api/recipes/{rid}", headers=_auth(token)).status_code == 204
    assert client.get(f"/api/recipes/{rid}", headers=_auth(token)).status_code == 404


def test_only_owner_can_delete(client):
    author = _login(client, "author")
    rid = _create(client, author)
    other = _login(client, "other")
    assert client.delete(f"/api/recipes/{rid}", headers=_auth(other)).status_code == 403


def test_write_requires_auth(client):
    assert client.put("/api/recipes/1", json=_payload()).status_code == 401
    assert client.delete("/api/recipes/1").status_code == 401
