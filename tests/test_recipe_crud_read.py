def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _recipe_payload(**overrides):
    data = {
        "title": "Tomato Pasta",
        "description": "Simple and quick",
        "servings": 2,
        "is_published": True,
        "ingredients": [
            {"name": "Pasta", "quantity": 200, "unit": "g"},
            {"name": "Tomato", "quantity": 3, "unit": None},
        ],
        "steps": [
            {"instruction": "Boil pasta", "duration_seconds": 600},
            {"instruction": "Add sauce"},
        ],
        "tags": ["Dinner", "dinner", "Quick"],
    }
    data.update(overrides)
    return data


def test_create_recipe(client):
    token = _login(client)
    resp = client.post("/api/recipes", headers=_auth(token), json=_recipe_payload())
    assert resp.status_code == 201
    body = resp.json()
    assert body["title"] == "Tomato Pasta"
    assert [i["position"] for i in body["ingredients"]] == [0, 1]
    assert [s["position"] for s in body["steps"]] == [0, 1]
    # Tags normalised and deduplicated.
    assert sorted(body["tags"]) == ["dinner", "quick"]


def test_create_requires_auth(client):
    resp = client.post("/api/recipes", json=_recipe_payload())
    assert resp.status_code == 401


def test_get_published_recipe_is_public(client):
    token = _login(client)
    rid = client.post("/api/recipes", headers=_auth(token), json=_recipe_payload()).json()["id"]
    resp = client.get(f"/api/recipes/{rid}")
    assert resp.status_code == 200
    assert resp.json()["id"] == rid


def test_draft_hidden_from_others(client):
    author = _login(client, "author")
    rid = client.post("/api/recipes", headers=_auth(author), json=_recipe_payload(is_published=False)).json()["id"]
    # Anonymous cannot see it.
    assert client.get(f"/api/recipes/{rid}").status_code == 404
    # Another user cannot see it.
    other = _login(client, "other")
    assert client.get(f"/api/recipes/{rid}", headers=_auth(other)).status_code == 404
    # Owner can.
    assert client.get(f"/api/recipes/{rid}", headers=_auth(author)).status_code == 200


def test_list_published_and_mine(client):
    token = _login(client)
    client.post("/api/recipes", headers=_auth(token), json=_recipe_payload(title="Pub", is_published=True))
    client.post("/api/recipes", headers=_auth(token), json=_recipe_payload(title="Draft", is_published=False))
    pub = client.get("/api/recipes").json()
    assert pub["total"] == 1
    mine = client.get("/api/recipes/mine", headers=_auth(token)).json()
    assert mine["total"] == 2
