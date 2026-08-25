def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _create(client, token, steps=None):
    payload = {
        "title": "Bread", "servings": 1, "is_published": True,
        "ingredients": [], "tags": [],
        "steps": steps if steps is not None else [
            {"instruction": "Mix", "duration_seconds": None},
            {"instruction": "Prove", "duration_seconds": 3600},
            {"instruction": "Bake", "duration_seconds": 1800},
        ],
    }
    return client.post("/api/recipes", headers=_auth(token), json=payload).json()["id"]


def test_list_cook_steps_public(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.get(f"/api/recipes/{rid}/cook/steps")
    assert resp.status_code == 200
    steps = resp.json()
    assert [s["position"] for s in steps] == [0, 1, 2]
    assert steps[1]["duration_seconds"] == 3600


def test_start_sets_first_step(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.post(f"/api/recipes/{rid}/cook/start", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_steps"] == 3
    assert body["current_step"] == 0
    assert body["is_finished"] is False
    assert body["step"]["instruction"] == "Mix"


def test_start_requires_auth(client):
    token = _login(client)
    rid = _create(client, token)
    assert client.post(f"/api/recipes/{rid}/cook/start").status_code == 401


def test_start_empty_recipe_is_finished(client):
    token = _login(client)
    rid = _create(client, token, steps=[])
    body = client.post(f"/api/recipes/{rid}/cook/start", headers=_auth(token)).json()
    assert body["is_finished"] is True
    assert body["step"] is None


def test_cook_steps_respects_visibility(client):
    author = _login(client, "author")
    payload = {"title": "Secret", "servings": 1, "is_published": False, "ingredients": [], "steps": [], "tags": []}
    rid = client.post("/api/recipes", headers=_auth(author), json=payload).json()["id"]
    assert client.get(f"/api/recipes/{rid}/cook/steps").status_code == 404
