def test_register_page_renders(client):
    resp = client.get("/register")
    assert resp.status_code == 200
    assert "Create your account" in resp.text


def test_register_creates_and_signs_in(client):
    resp = client.post(
        "/register",
        data={"email": "cook@example.com", "username": "cook", "password": "strong-pass-1"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/"
    assert "session" in resp.cookies
    # The session cookie now identifies the user on subsequent pages.
    home = client.get("/")
    assert "cook" in home.text
    assert "Log out" in home.text


def test_register_shows_validation_error(client):
    resp = client.post(
        "/register",
        data={"email": "bad", "username": "cook", "password": "strong-pass-1"},
    )
    assert resp.status_code == 400
    assert "email" in resp.text.lower()


def test_register_shows_conflict_error(client):
    payload = {"email": "cook@example.com", "username": "cook", "password": "strong-pass-1"}
    client.post("/register", data=payload)
    resp = client.post(
        "/register",
        data={"email": "cook@example.com", "username": "other", "password": "strong-pass-1"},
    )
    assert resp.status_code == 409
    assert "already exists" in resp.text


def test_logged_in_user_redirected_from_register(client):
    client.post(
        "/register",
        data={"email": "cook@example.com", "username": "cook", "password": "strong-pass-1"},
    )
    resp = client.get("/register", follow_redirects=False)
    assert resp.status_code == 303
