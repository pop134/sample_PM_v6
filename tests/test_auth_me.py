def _register_and_login(client, **overrides):
    data = {"email": "cook@example.com", "username": "cook", "password": "strong-pass-1"}
    data.update(overrides)
    client.post("/api/auth/register", json=data)
    resp = client.post(
        "/api/auth/login",
        json={"identifier": data["username"], "password": data["password"]},
    )
    return resp.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_me_returns_current_user(client):
    token = _register_and_login(client)
    resp = client.get("/api/auth/me", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json()["username"] == "cook"


def test_me_requires_authentication(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_me_rejects_bad_token(client):
    resp = client.get("/api/auth/me", headers=_auth("not-a-real-token"))
    assert resp.status_code == 401


def test_me_rejects_malformed_header(client):
    _register_and_login(client)
    resp = client.get("/api/auth/me", headers={"Authorization": "Basic abc"})
    assert resp.status_code == 401
