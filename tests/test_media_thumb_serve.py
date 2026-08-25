import io

from PIL import Image


def _png(w=500, h=300):
    buf = io.BytesIO(); Image.new("RGB", (w, h), (10, 120, 200)).save(buf, format="PNG"); return buf.getvalue()


def _login(client):
    client.post("/api/auth/register", json={"email": "c@e.com", "username": "cook", "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": "cook", "password": "strong-pass-1"}).json()["access_token"]


def _upload(client, token, data):
    return client.post("/api/media", headers={"Authorization": f"Bearer {token}"},
                       files={"file": ("p.png", io.BytesIO(data), "image/png")}).json()


def test_thumbnail_served_as_jpeg(client):
    token = _login(client)
    body = _upload(client, token, _png(500, 300))
    assert body["thumbnail_url"] == f"/api/media/{body['id']}/thumb"
    resp = client.get(body["thumbnail_url"])
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/jpeg"
    thumb = Image.open(io.BytesIO(resp.content))
    assert max(thumb.size) <= 320


def test_thumbnail_falls_back_for_bad_image(client):
    token = _login(client)
    # Passes magic-byte check but is not a real PNG -> no thumbnail possible.
    body = _upload(client, token, b"\x89PNG\r\n\x1a\n" + b"\x00" * 40)
    resp = client.get(f"/api/media/{body['id']}/thumb")
    assert resp.status_code == 200
    # Falls back to the original content type.
    assert resp.headers["content-type"] == "image/png"


def test_thumbnail_unknown_asset_404(client):
    assert client.get("/api/media/9999/thumb").status_code == 404
