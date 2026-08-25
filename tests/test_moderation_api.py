from app.models import User


def _login(client, username):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _make_staff(session_factory, username):
    db = session_factory()
    try:
        u = db.query(User).filter(User.username == username).one()
        u.is_staff = True
        db.commit()
    finally:
        db.close()


def _reported_review(client):
    author = _login(client, "author")
    cid = client.post("/api/cooks", headers=_auth(author), json={"title": "Cook"}).json()["id"]
    client.patch(f"/api/cooks/{cid}", headers=_auth(author), json={"is_public": True})
    reviewer = _login(client, "reviewer")
    rid = client.post(f"/api/cooks/{cid}/reviews", headers=_auth(reviewer), json={"rating": 1, "comment": "abuse"}).json()["id"]
    reporter = _login(client, "reporter")
    report_id = client.post(f"/api/reviews/{rid}/report", headers=_auth(reporter), json={"reason": "abusive"}).json()["id"]
    return cid, rid, report_id


def test_non_staff_cannot_access_queue(client):
    token = _login(client, "plain")
    assert client.get("/api/moderation/reports", headers=_auth(token)).status_code == 403


def test_staff_sees_queue(client, session_factory):
    _reported_review(client)
    token = _login(client, "mod")
    _make_staff(session_factory, "mod")
    resp = client.get("/api/moderation/reports", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json()["total"] == 1


def test_hide_action_hides_review(client, session_factory):
    cid, rid, report_id = _reported_review(client)
    token = _login(client, "mod")
    _make_staff(session_factory, "mod")
    resp = client.post(f"/api/moderation/reports/{report_id}/resolve",
                       headers=_auth(token), json={"action": "hide", "note": "removed"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "resolved"
    # Hidden review no longer appears publicly.
    assert client.get(f"/api/cooks/{cid}/reviews").json()["total"] == 0
    assert client.get(f"/api/cooks/{cid}/rating").json()["count"] == 0
    # Queue is now empty.
    assert client.get("/api/moderation/reports", headers=_auth(token)).json()["total"] == 0


def test_dismiss_action_keeps_review(client, session_factory):
    cid, rid, report_id = _reported_review(client)
    token = _login(client, "mod")
    _make_staff(session_factory, "mod")
    resp = client.post(f"/api/moderation/reports/{report_id}/resolve",
                       headers=_auth(token), json={"action": "dismiss"})
    assert resp.json()["status"] == "dismissed"
    assert client.get(f"/api/cooks/{cid}/reviews").json()["total"] == 1


def test_double_resolve_conflict(client, session_factory):
    cid, rid, report_id = _reported_review(client)
    token = _login(client, "mod")
    _make_staff(session_factory, "mod")
    client.post(f"/api/moderation/reports/{report_id}/resolve", headers=_auth(token), json={"action": "dismiss"})
    resp = client.post(f"/api/moderation/reports/{report_id}/resolve", headers=_auth(token), json={"action": "hide"})
    assert resp.status_code == 409
