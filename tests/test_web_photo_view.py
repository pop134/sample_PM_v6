import io
from PIL import Image


def _png():
    b = io.BytesIO(); Image.new("RGB", (240, 160), (30, 60, 90)).save(b, format="PNG"); return b.getvalue()


def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _upload(client, token):
    return client.post("/api/media", headers={"Authorization": f"Bearer {token}"},
                       files={"file": ("p.png", io.BytesIO(_png()), "image/png")}).json()["id"]


def test_photo_detail_shows_image(client):
    token = _login(client)
    aid = _upload(client, token)
    resp = client.get(f"/photos/{aid}")
    assert resp.status_code == 200
    assert f"/api/media/{aid}/raw" in resp.text
    assert "Delete photo" in resp.text
    assert "240 × 160" in resp.text


def test_detail_requires_login(client):
    resp = client.get("/photos/1", follow_redirects=False)
    assert resp.status_code == 303


def test_cannot_view_others_photo(client):
    token = _login(client, "owner")
    aid = _upload(client, token)
    client.cookies.clear()
    _login(client, "other")
    assert client.get(f"/photos/{aid}").status_code == 404


def test_delete_photo(client):
    token = _login(client)
    aid = _upload(client, token)
    resp = client.post(f"/photos/{aid}/delete", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/photos"
    assert client.get(f"/photos/{aid}").status_code == 404
