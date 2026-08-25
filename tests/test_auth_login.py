def _register(client, **overrides):
    data = {"email": "cook@example.com", "username": "cook", "password": "strong-pass-1"}
    data.update(overrides)
    return client.post("/api/auth/register", json=data)


def test_login_with_email(client):
    _register(client)
    resp = client.post(
        "/api/auth/login",
        json={"identifier": "cook@example.com", "password": "strong-pass-1"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["expires_at"]


def test_login_with_username(client):
    _register(client)
    resp = client.post(
        "/api/auth/login",
        json={"identifier": "cook", "password": "strong-pass-1"},
    )
    assert resp.status_code == 200


def test_wrong_password_rejected(client):
    _register(client)
    resp = client.post(
        "/api/auth/login",
        json={"identifier": "cook", "password": "wrong-pass"},
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "authentication_error"


def test_unknown_user_rejected(client):
    resp = client.post(
        "/api/auth/login",
        json={"identifier": "ghost", "password": "whatever-1"},
    )
    assert resp.status_code == 401


def test_each_login_issues_a_distinct_token(client):
    _register(client)
    creds = {"identifier": "cook", "password": "strong-pass-1"}
    t1 = client.post("/api/auth/login", json=creds).json()["access_token"]
    t2 = client.post("/api/auth/login", json=creds).json()["access_token"]
    assert t1 != t2
