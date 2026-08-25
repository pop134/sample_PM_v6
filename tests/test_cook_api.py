def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _recipe(client, token, published=True):
    return client.post("/api/recipes", headers=_auth(token),
                       json={"title": "Stew", "servings": 2, "is_published": published, "ingredients": [], "steps": [], "tags": []}).json()["id"]


def test_start_freeform_cook(client):
    token = _login(client)
    resp = client.post("/api/cooks", headers=_auth(token), json={"title": "Weeknight experiment"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["display_title"] == "Weeknight experiment"
    assert body["is_finished"] is False
    assert body["started_at"]


def test_start_cook_against_recipe(client):
    token = _login(client)
    rid = _recipe(client, token)
    resp = client.post("/api/cooks", headers=_auth(token), json={"recipe_id": rid})
    assert resp.status_code == 201
    assert resp.json()["display_title"] == "Stew"


def test_cannot_start_against_hidden_recipe(client):
    author = _login(client, "author")
    rid = _recipe(client, author, published=False)
    other = _login(client, "other")
    resp = client.post("/api/cooks", headers=_auth(other), json={"recipe_id": rid})
    assert resp.status_code == 404


def test_update_and_finish(client):
    token = _login(client)
    cid = client.post("/api/cooks", headers=_auth(token), json={"title": "Roast"}).json()["id"]
    upd = client.patch(f"/api/cooks/{cid}", headers=_auth(token),
                       json={"notes": "Golden", "outcome": "great", "self_rating": 5, "is_public": True})
    assert upd.status_code == 200
    assert upd.json()["self_rating"] == 5
    assert upd.json()["is_public"] is True
    fin = client.post(f"/api/cooks/{cid}/finish", headers=_auth(token))
    assert fin.json()["is_finished"] is True
    assert fin.json()["finished_at"]


def test_rating_out_of_range_rejected(client):
    token = _login(client)
    cid = client.post("/api/cooks", headers=_auth(token), json={"title": "X"}).json()["id"]
    assert client.patch(f"/api/cooks/{cid}", headers=_auth(token), json={"self_rating": 9}).status_code == 422


def test_history_is_owner_scoped(client):
    token = _login(client)
    client.post("/api/cooks", headers=_auth(token), json={"title": "A"})
    client.post("/api/cooks", headers=_auth(token), json={"title": "B"})
    other = _login(client, "other")
    client.post("/api/cooks", headers=_auth(other), json={"title": "C"})
    assert client.get("/api/cooks", headers=_auth(token)).json()["total"] == 2
    assert client.get("/api/cooks", headers=_auth(other)).json()["total"] == 1


def test_cannot_access_others_cook(client):
    owner = _login(client, "owner")
    cid = client.post("/api/cooks", headers=_auth(owner), json={"title": "Mine"}).json()["id"]
    other = _login(client, "other")
    assert client.get(f"/api/cooks/{cid}", headers=_auth(other)).status_code == 404


def test_requires_auth(client):
    assert client.get("/api/cooks").status_code == 401
    assert client.post("/api/cooks", json={"title": "x"}).status_code == 401
