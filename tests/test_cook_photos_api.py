import io
from PIL import Image


def _png():
    b = io.BytesIO(); Image.new("RGB", (80, 80), (9, 9, 9)).save(b, format="PNG"); return b.getvalue()


def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _cook(client, token):
    return client.post("/api/cooks", headers=_auth(token), json={"title": "Cook"}).json()["id"]


def _photo(client, token):
    return client.post("/api/media", headers=_auth(token),
                       files={"file": ("p.png", io.BytesIO(_png()), "image/png")}).json()["id"]


def test_attach_and_detach(client):
    token = _login(client)
    cid = _cook(client, token)
    pid = _photo(client, token)
    resp = client.post(f"/api/cooks/{cid}/photos", headers=_auth(token), json={"media_id": pid})
    assert resp.status_code == 200
    assert [p["media_id"] for p in resp.json()["photos"]] == [pid]
    # Idempotent
    resp2 = client.post(f"/api/cooks/{cid}/photos", headers=_auth(token), json={"media_id": pid})
    assert len(resp2.json()["photos"]) == 1
    # Detach
    d = client.delete(f"/api/cooks/{cid}/photos/{pid}", headers=_auth(token))
    assert d.status_code == 200
    assert d.json()["photos"] == []


def test_cannot_attach_others_photo(client):
    token = _login(client)
    cid = _cook(client, token)
    other = _login(client, "other")
    pid = _photo(client, other)
    assert client.post(f"/api/cooks/{cid}/photos", headers=_auth(token), json={"media_id": pid}).status_code == 404


def test_cannot_attach_to_others_cook(client):
    owner = _login(client, "owner")
    cid = _cook(client, owner)
    other = _login(client, "other")
    pid = _photo(client, other)
    assert client.post(f"/api/cooks/{cid}/photos", headers=_auth(other), json={"media_id": pid}).status_code == 404


def test_detach_missing_photo(client):
    token = _login(client)
    cid = _cook(client, token)
    assert client.delete(f"/api/cooks/{cid}/photos/999", headers=_auth(token)).status_code == 404
