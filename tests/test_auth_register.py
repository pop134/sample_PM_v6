def _payload(**overrides):
    data = {
        "email": "cook@example.com",
        "username": "cook",
        "password": "strong-pass-1",
    }
    data.update(overrides)
    return data


def test_register_creates_account(client):
    resp = client.post("/api/auth/register", json=_payload())
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "cook@example.com"
    assert body["username"] == "cook"
    assert body["is_active"] is True
    assert body["profile"] is not None
    assert "password" not in body
    assert "password_hash" not in body


def test_duplicate_email_conflicts(client):
    client.post("/api/auth/register", json=_payload())
    resp = client.post("/api/auth/register", json=_payload(username="other"))
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "conflict"


def test_duplicate_username_conflicts(client):
    client.post("/api/auth/register", json=_payload())
    resp = client.post(
        "/api/auth/register", json=_payload(email="other@example.com")
    )
    assert resp.status_code == 409


def test_email_is_normalised(client):
    resp = client.post("/api/auth/register", json=_payload(email="Cook@Example.COM"))
    assert resp.status_code == 201
    assert resp.json()["email"] == "cook@example.com"


def test_invalid_inputs_rejected(client):
    for bad in [
        _payload(email="not-an-email"),
        _payload(username="ab"),
        _payload(username="has space"),
        _payload(password="short"),
    ]:
        resp = client.post("/api/auth/register", json=bad)
        assert resp.status_code == 422
