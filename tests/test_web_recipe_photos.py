import io
from PIL import Image


def _png():
    b = io.BytesIO(); Image.new("RGB", (120, 120), (1, 2, 3)).save(b, format="PNG"); return b.getvalue()


def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _recipe(client, token):
    return client.post("/api/recipes", headers={"Authorization": f"Bearer {token}"},
                       json={"title": "Dish", "servings": 1, "is_published": True, "ingredients": [], "steps": [], "tags": []}).json()["id"]


def _photo(client, token):
    return client.post("/api/media", headers={"Authorization": f"Bearer {token}"},
                       files={"file": ("p.png", io.BytesIO(_png()), "image/png")}).json()["id"]


def test_manage_page_lists_gallery(client):
    token = _login(client)
    rid = _recipe(client, token)
    _photo(client, token)
    resp = client.get(f"/recipes/{rid}/photos")
    assert resp.status_code == 200
    assert "Add from your gallery" in resp.text
    assert "Attach" in resp.text


def test_attach_photo_flow(client):
    token = _login(client)
    rid = _recipe(client, token)
    pid = _photo(client, token)
    resp = client.post(f"/recipes/{rid}/photos/attach", data={"media_id": str(pid)}, follow_redirects=False)
    assert resp.status_code == 303
    page = client.get(f"/recipes/{rid}/photos")
    assert f"/api/media/{pid}/thumb" in page.text


def test_manage_requires_owner(client):
    token = _login(client, "owner")
    rid = _recipe(client, token)
    client.cookies.clear()
    _login(client, "other")
    assert client.get(f"/recipes/{rid}/photos").status_code == 404
