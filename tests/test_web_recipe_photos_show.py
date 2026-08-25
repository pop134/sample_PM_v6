import io
from PIL import Image


def _png():
    b = io.BytesIO(); Image.new("RGB", (120, 120), (5, 5, 5)).save(b, format="PNG"); return b.getvalue()


def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _recipe(client, token):
    return client.post("/api/recipes", headers={"Authorization": f"Bearer {token}"},
                       json={"title": "Dish", "servings": 1, "is_published": True, "ingredients": [], "steps": [], "tags": []}).json()["id"]


def _photo(client, token):
    return client.post("/api/media", headers={"Authorization": f"Bearer {token}"},
                       files={"file": ("p.png", io.BytesIO(_png()), "image/png")}).json()["id"]


def _attach(client, rid, pid):
    client.post(f"/recipes/{rid}/photos/attach", data={"media_id": str(pid)})


def test_attached_photo_shown_on_detail(client):
    token = _login(client)
    rid = _recipe(client, token)
    pid = _photo(client, token)
    _attach(client, rid, pid)
    resp = client.get(f"/recipes/{rid}")
    assert f"/api/media/{pid}/thumb" in resp.text
    assert "Manage photos" in resp.text


def test_attached_photo_visible_to_public(client):
    token = _login(client)
    rid = _recipe(client, token)
    pid = _photo(client, token)
    _attach(client, rid, pid)
    client.cookies.clear()
    resp = client.get(f"/recipes/{rid}")
    assert f"/api/media/{pid}/thumb" in resp.text
    assert "Manage photos" not in resp.text


def test_detach_removes_photo(client):
    token = _login(client)
    rid = _recipe(client, token)
    pid = _photo(client, token)
    _attach(client, rid, pid)
    resp = client.post(f"/recipes/{rid}/photos/detach", data={"media_id": str(pid)}, follow_redirects=False)
    assert resp.status_code == 303
    detail = client.get(f"/recipes/{rid}")
    assert f"/api/media/{pid}/thumb" not in detail.text
