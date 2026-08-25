import io
from PIL import Image


def _png():
    b = io.BytesIO(); Image.new("RGB", (60, 60), (7, 7, 7)).save(b, format="PNG"); return b.getvalue()


def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _cook(client):
    resp = client.post("/cooks/new", data={"title": "Bake"}, follow_redirects=False)
    return resp.headers["location"].rsplit("/", 1)[1]


def _photo(client, token):
    return client.post("/api/media", headers={"Authorization": f"Bearer {token}"},
                       files={"file": ("p.png", io.BytesIO(_png()), "image/png")}).json()["id"]


def test_edit_updates_fields(client):
    _login(client)
    cid = _cook(client)
    resp = client.post(f"/cooks/{cid}/edit",
                       data={"notes": "Crispy", "outcome": "great", "self_rating": "4", "is_public": "true"},
                       follow_redirects=False)
    assert resp.status_code == 303
    detail = client.get(f"/cooks/{cid}")
    assert "Crispy" in detail.text
    assert "great" in detail.text
    assert "4/5" in detail.text
    assert "Public" in detail.text


def test_finish_from_detail(client):
    _login(client)
    cid = _cook(client)
    assert "Mark finished" in client.get(f"/cooks/{cid}").text
    resp = client.post(f"/cooks/{cid}/finish", follow_redirects=False)
    assert resp.status_code == 303
    detail = client.get(f"/cooks/{cid}")
    assert "Finished" in detail.text
    assert "Mark finished" not in detail.text


def test_attach_and_detach_photo(client):
    token = _login(client)
    cid = _cook(client)
    pid = _photo(client, token)
    client.post(f"/cooks/{cid}/photos/attach", data={"media_id": str(pid)})
    assert f"/api/media/{pid}/thumb" in client.get(f"/cooks/{cid}").text
    client.post(f"/cooks/{cid}/photos/detach", data={"media_id": str(pid)})
    assert f"/api/media/{pid}/thumb" not in client.get(f"/cooks/{cid}").text


def test_edit_requires_login(client):
    resp = client.get("/cooks/1/edit", follow_redirects=False)
    assert resp.status_code == 303
