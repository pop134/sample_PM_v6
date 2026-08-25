import io

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def test_upload_png(client):
    token = _login(client)
    resp = client.post("/api/media", headers=_auth(token),
                       files={"file": ("pic.png", io.BytesIO(PNG), "image/png")})
    assert resp.status_code == 201
    body = resp.json()
    assert body["content_type"] == "image/png"
    assert body["byte_size"] == len(PNG)
    assert body["url"] == f"/api/media/{body['id']}/raw"


def test_upload_requires_auth(client):
    resp = client.post("/api/media", files={"file": ("pic.png", io.BytesIO(PNG), "image/png")})
    assert resp.status_code == 401


def test_reject_non_image(client):
    token = _login(client)
    resp = client.post("/api/media", headers=_auth(token),
                       files={"file": ("note.txt", io.BytesIO(b"just text, not an image"), "text/plain")})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_error"


def test_reject_spoofed_content_type(client):
    token = _login(client)
    # Claims to be a PNG but the bytes are not.
    resp = client.post("/api/media", headers=_auth(token),
                       files={"file": ("fake.png", io.BytesIO(b"totally not a png file here"), "image/png")})
    assert resp.status_code == 422
