def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_update_fields(client):
    token = _login(client)
    resp = client.patch("/api/me/profile", headers=_auth(token), json={"display_name": "Head Cook", "bio": "Pasta fan"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["display_name"] == "Head Cook"
    assert body["bio"] == "Pasta fan"


def test_partial_update_leaves_other_fields(client):
    token = _login(client)
    client.patch("/api/me/profile", headers=_auth(token), json={"display_name": "Head Cook"})
    resp = client.patch("/api/me/profile", headers=_auth(token), json={"bio": "New bio"})
    assert resp.json()["display_name"] == "Head Cook"
    assert resp.json()["bio"] == "New bio"


def test_preferences_merge(client):
    token = _login(client)
    client.patch("/api/me/profile", headers=_auth(token), json={"preferences": {"units": "metric"}})
    resp = client.patch("/api/me/profile", headers=_auth(token), json={"preferences": {"theme": "dark"}})
    assert resp.json()["preferences"] == {"units": "metric", "theme": "dark"}


def test_unknown_field_rejected(client):
    token = _login(client)
    resp = client.patch("/api/me/profile", headers=_auth(token), json={"is_admin": True})
    assert resp.status_code == 422


def test_update_requires_auth(client):
    assert client.patch("/api/me/profile", json={"bio": "x"}).status_code == 401
