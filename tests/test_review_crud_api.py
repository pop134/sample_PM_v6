def _login(client, username):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _public_cook(client, token):
    cid = client.post("/api/cooks", headers=_auth(token), json={"title": "Cook"}).json()["id"]
    client.patch(f"/api/cooks/{cid}", headers=_auth(token), json={"is_public": True})
    return cid


def test_create_review(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    rev = _login(client, "rev")
    resp = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(rev), json={"rating": 5, "comment": "Great!"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["rating"] == 5
    assert body["reviewer_username"] == "rev"


def test_cannot_review_own_cook(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    resp = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(author), json={"rating": 5})
    assert resp.status_code == 403


def test_cannot_review_private_cook(client):
    author = _login(client, "author")
    cid = client.post("/api/cooks", headers=_auth(author), json={"title": "Secret"}).json()["id"]
    rev = _login(client, "rev")
    resp = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(rev), json={"rating": 3})
    assert resp.status_code == 404


def test_one_review_conflict(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    rev = _login(client, "rev")
    client.post(f"/api/cooks/{cid}/reviews", headers=_auth(rev), json={"rating": 4})
    resp = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(rev), json={"rating": 2})
    assert resp.status_code == 409


def test_update_and_delete_own_review(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    rev = _login(client, "rev")
    rid = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(rev), json={"rating": 4}).json()["id"]
    upd = client.patch(f"/api/reviews/{rid}", headers=_auth(rev), json={"rating": 2, "comment": "Changed"})
    assert upd.status_code == 200
    assert upd.json()["rating"] == 2
    assert client.delete(f"/api/reviews/{rid}", headers=_auth(rev)).status_code == 204


def test_cannot_edit_others_review(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    rev = _login(client, "rev")
    rid = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(rev), json={"rating": 4}).json()["id"]
    other = _login(client, "other")
    assert client.patch(f"/api/reviews/{rid}", headers=_auth(other), json={"rating": 1}).status_code == 403
    assert client.delete(f"/api/reviews/{rid}", headers=_auth(other)).status_code == 403


def test_rating_range_and_auth(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    rev = _login(client, "rev")
    assert client.post(f"/api/cooks/{cid}/reviews", headers=_auth(rev), json={"rating": 7}).status_code == 422
    assert client.post(f"/api/cooks/{cid}/reviews", json={"rating": 3}).status_code == 401
