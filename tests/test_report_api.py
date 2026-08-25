def _login(client, username):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _reviewed_cook(client):
    author = _login(client, "author")
    cid = client.post("/api/cooks", headers=_auth(author), json={"title": "Cook"}).json()["id"]
    client.patch(f"/api/cooks/{cid}", headers=_auth(author), json={"is_public": True})
    reviewer = _login(client, "reviewer")
    rid = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(reviewer), json={"rating": 1, "comment": "rude"}).json()["id"]
    return rid


def test_report_review(client):
    rid = _reviewed_cook(client)
    reporter = _login(client, "reporter")
    resp = client.post(f"/api/reviews/{rid}/report", headers=_auth(reporter), json={"reason": "Abusive language"})
    assert resp.status_code == 201
    assert resp.json()["status"] == "open"


def test_cannot_report_own_review(client):
    author = _login(client, "author")
    cid = client.post("/api/cooks", headers=_auth(author), json={"title": "Cook"}).json()["id"]
    client.patch(f"/api/cooks/{cid}", headers=_auth(author), json={"is_public": True})
    reviewer = _login(client, "reviewer")
    rid = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(reviewer), json={"rating": 2}).json()["id"]
    assert client.post(f"/api/reviews/{rid}/report", headers=_auth(reviewer), json={"reason": "x"}).status_code == 403


def test_duplicate_report_conflict(client):
    rid = _reviewed_cook(client)
    reporter = _login(client, "reporter")
    client.post(f"/api/reviews/{rid}/report", headers=_auth(reporter), json={"reason": "Spam"})
    resp = client.post(f"/api/reviews/{rid}/report", headers=_auth(reporter), json={"reason": "Spam again"})
    assert resp.status_code == 409


def test_report_unknown_review(client):
    reporter = _login(client, "reporter")
    assert client.post("/api/reviews/999/report", headers=_auth(reporter), json={"reason": "x"}).status_code == 404


def test_report_requires_reason_and_auth(client):
    rid = _reviewed_cook(client)
    reporter = _login(client, "reporter")
    assert client.post(f"/api/reviews/{rid}/report", headers=_auth(reporter), json={"reason": ""}).status_code == 422
    assert client.post(f"/api/reviews/{rid}/report", json={"reason": "x"}).status_code == 401
