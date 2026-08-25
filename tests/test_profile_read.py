def _register_and_login(client, email="cook@example.com", username="cook"):
    client.post("/api/auth/register", json={"email": email, "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_read_own_profile(client):
    token = _register_and_login(client)
    resp = client.get("/api/me/profile", headers=_auth(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["display_name"] is None
    assert body["preferences"] == {}


def test_own_profile_requires_auth(client):
    assert client.get("/api/me/profile").status_code == 401


def test_read_public_profile(client):
    _register_and_login(client, username="alice", email="alice@example.com")
    # Fetch alice's id via her own token would need auth; use the me endpoint.
    token = _register_and_login(client, username="bob", email="bob@example.com")
    me = client.get("/api/auth/me", headers=_auth(token)).json()
    resp = client.get(f"/api/users/{me['id']}/profile")
    assert resp.status_code == 200
    body = resp.json()
    assert body["username"] == "bob"
    assert "email" not in body


def test_public_profile_unknown_user(client):
    resp = client.get("/api/users/9999/profile")
    assert resp.status_code == 404
