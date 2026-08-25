def _login(client, username):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _public_cook(client, token):
    cid = client.post("/api/cooks", headers=_auth(token), json={"title": "Cook"}).json()["id"]
    client.patch(f"/api/cooks/{cid}", headers=_auth(token), json={"is_public": True})
    return cid


def _review(client, cid, username, rating):
    t = _login(client, username)
    client.post(f"/api/cooks/{cid}/reviews", headers=_auth(t), json={"rating": rating})


def test_list_reviews_public(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    _review(client, cid, "revone", 5)
    _review(client, cid, "revtwo", 3)
    resp = client.get(f"/api/cooks/{cid}/reviews")  # no auth
    assert resp.status_code == 200
    assert resp.json()["total"] == 2


def test_rating_summary(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    _review(client, cid, "revone", 5)
    _review(client, cid, "revtwo", 4)
    resp = client.get(f"/api/cooks/{cid}/rating")
    assert resp.status_code == 200
    assert resp.json() == {"count": 2, "average": 4.5}


def test_rating_summary_empty(client):
    author = _login(client, "author")
    cid = _public_cook(client, author)
    assert client.get(f"/api/cooks/{cid}/rating").json() == {"count": 0, "average": 0.0}


def test_list_private_cook_404(client):
    author = _login(client, "author")
    cid = client.post("/api/cooks", headers=_auth(author), json={"title": "Secret"}).json()["id"]
    assert client.get(f"/api/cooks/{cid}/reviews").status_code == 404
    assert client.get(f"/api/cooks/{cid}/rating").status_code == 404
