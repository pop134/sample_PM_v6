import io
from PIL import Image


def _png():
    b = io.BytesIO(); Image.new("RGB", (300, 200), (0, 150, 100)).save(b, format="PNG"); return b.getvalue()


def _login(client):
    client.post("/register", data={"email": "c@e.com", "username": "cook", "password": "strong-pass-1"})


def test_upload_page_requires_login(client):
    resp = client.get("/photos/upload", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_upload_page_renders(client):
    _login(client)
    resp = client.get("/photos/upload")
    assert resp.status_code == 200
    assert "Add a photo" in resp.text
    assert 'type="file"' in resp.text


def test_upload_saves_and_shows_preview(client):
    _login(client)
    resp = client.post("/photos/upload", files={"file": ("p.png", io.BytesIO(_png()), "image/png")})
    assert resp.status_code == 200
    assert "Photo saved" in resp.text
    assert "/thumb" in resp.text


def test_upload_rejects_non_image(client):
    _login(client)
    resp = client.post("/photos/upload", files={"file": ("n.txt", io.BytesIO(b"not an image at all"), "text/plain")})
    assert resp.status_code == 422
    assert "accepted" in resp.text.lower()
