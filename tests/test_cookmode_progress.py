def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _create(client, token):
    payload = {
        "title": "Bread", "servings": 1, "is_published": True, "ingredients": [], "tags": [],
        "steps": [{"instruction": "Mix"}, {"instruction": "Prove"}, {"instruction": "Bake"}],
    }
    return client.post("/api/recipes", headers=_auth(token), json=payload).json()["id"]


def test_advance_through_steps(client):
    token = _login(client)
    rid = _create(client, token)
    client.post(f"/api/recipes/{rid}/cook/start", headers=_auth(token))
    s1 = client.post(f"/api/recipes/{rid}/cook/advance", headers=_auth(token)).json()
    assert s1["current_step"] == 1
    assert s1["step"]["instruction"] == "Prove"
    client.post(f"/api/recipes/{rid}/cook/advance", headers=_auth(token))
    s3 = client.post(f"/api/recipes/{rid}/cook/advance", headers=_auth(token)).json()
    assert s3["is_finished"] is True
    assert s3["step"] is None


def test_back_step(client):
    token = _login(client)
    rid = _create(client, token)
    client.post(f"/api/recipes/{rid}/cook/start", headers=_auth(token))
    client.post(f"/api/recipes/{rid}/cook/advance", headers=_auth(token))
    back = client.post(f"/api/recipes/{rid}/cook/back", headers=_auth(token)).json()
    assert back["current_step"] == 0
    assert back["step"]["instruction"] == "Mix"


def test_back_from_finished_returns_last_step(client):
    token = _login(client)
    rid = _create(client, token)
    client.post(f"/api/recipes/{rid}/cook/start", headers=_auth(token))
    client.post(f"/api/recipes/{rid}/cook/finish", headers=_auth(token))
    back = client.post(f"/api/recipes/{rid}/cook/back", headers=_auth(token)).json()
    assert back["is_finished"] is False
    assert back["current_step"] == 2
    assert back["step"]["instruction"] == "Bake"


def test_state_requires_start(client):
    token = _login(client)
    rid = _create(client, token)
    assert client.get(f"/api/recipes/{rid}/cook", headers=_auth(token)).status_code == 404


def test_get_state_after_start(client):
    token = _login(client)
    rid = _create(client, token)
    client.post(f"/api/recipes/{rid}/cook/start", headers=_auth(token))
    state = client.get(f"/api/recipes/{rid}/cook", headers=_auth(token)).json()
    assert state["current_step"] == 0
