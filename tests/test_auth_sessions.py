def _register(client, **overrides):
    data = {"email": "cook@example.com", "username": "cook", "password": "strong-pass-1"}
    data.update(overrides)
    client.post("/api/auth/register", json=data)


def _login(client, username="cook", password="strong-pass-1"):
    resp = client.post("/api/auth/login", json={"identifier": username, "password": password})
    return resp.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_logout_revokes_current_session(client):
    _register(client)
    token = _login(client)
    assert client.post("/api/auth/logout", headers=_auth(token)).status_code == 204
    # The token no longer works.
    assert client.get("/api/auth/me", headers=_auth(token)).status_code == 401


def test_logout_requires_auth(client):
    assert client.post("/api/auth/logout").status_code == 401


def test_list_sessions(client):
    _register(client)
    t1 = _login(client)
    _login(client)  # a second active session
    resp = client.get("/api/auth/sessions", headers=_auth(t1))
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_logout_others_keeps_current(client):
    _register(client)
    t1 = _login(client)
    t2 = _login(client)
    resp = client.post("/api/auth/logout-others", headers=_auth(t1))
    assert resp.status_code == 200
    assert resp.json()["revoked"] == 1
    # Current session still valid, the other is gone.
    assert client.get("/api/auth/me", headers=_auth(t1)).status_code == 200
    assert client.get("/api/auth/me", headers=_auth(t2)).status_code == 401
