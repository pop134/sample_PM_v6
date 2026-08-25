import io

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40


def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _upload(client, token, data=PNG, name="pic.png"):
    return client.post("/api/media", headers=_auth(token),
                       files={"file": (name, io.BytesIO(data), "image/png")}).json()["id"]


def test_list_own_media(client):
    token = _login(client)
    _upload(client, token)
    _upload(client, token)
    resp = client.get("/api/media", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json()["total"] == 2


def test_get_metadata_owner_only(client):
    token = _login(client)
    aid = _upload(client, token)
    other = _login(client, "other")
    assert client.get(f"/api/media/{aid}", headers=_auth(token)).status_code == 200
    assert client.get(f"/api/media/{aid}", headers=_auth(other)).status_code == 404


def test_raw_is_public_and_returns_bytes(client):
    token = _login(client)
    aid = _upload(client, token)
    resp = client.get(f"/api/media/{aid}/raw")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/png"
    assert resp.content == PNG


def test_delete_removes_asset(client):
    token = _login(client)
    aid = _upload(client, token)
    assert client.delete(f"/api/media/{aid}", headers=_auth(token)).status_code == 204
    assert client.get(f"/api/media/{aid}/raw").status_code == 404


def test_cannot_delete_others_media(client):
    token = _login(client)
    aid = _upload(client, token)
    other = _login(client, "other")
    assert client.delete(f"/api/media/{aid}", headers=_auth(other)).status_code == 404
