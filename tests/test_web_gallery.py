import io
from PIL import Image


def _png():
    b = io.BytesIO(); Image.new("RGB", (200, 200), (100, 50, 150)).save(b, format="PNG"); return b.getvalue()


def _login(client):
    client.post("/register", data={"email": "c@e.com", "username": "cook", "password": "strong-pass-1"})
    return client.cookies.get("session")


def _upload(client, token):
    client.post("/api/media", headers={"Authorization": f"Bearer {token}"},
                files={"file": ("p.png", io.BytesIO(_png()), "image/png")})


def test_gallery_requires_login(client):
    resp = client.get("/photos", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_empty_gallery(client):
    _login(client)
    resp = client.get("/photos")
    assert resp.status_code == 200
    assert "haven't saved any photos" in resp.text


def test_gallery_shows_thumbnails(client):
    token = _login(client)
    _upload(client, token)
    _upload(client, token)
    resp = client.get("/photos")
    assert resp.text.count("/thumb") == 2


def test_gallery_only_shows_own(client):
    token = _login(client)
    _upload(client, token)
    client.cookies.clear()
    client.post("/register", data={"email": "o@e.com", "username": "other", "password": "strong-pass-1"})
    resp = client.get("/photos")
    assert "haven't saved any photos" in resp.text
