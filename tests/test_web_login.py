def _register(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    # Registration signs in; clear the cookie so we can test login flow.
    client.cookies.clear()


def test_login_page_renders(client):
    resp = client.get("/login")
    assert resp.status_code == 200
    assert "Welcome back" in resp.text


def test_login_success_sets_cookie(client):
    _register(client)
    resp = client.post(
        "/login",
        data={"identifier": "cook", "password": "strong-pass-1"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert "session" in resp.cookies
    assert "Log out" in client.get("/").text


def test_login_wrong_password_shows_error(client):
    _register(client)
    resp = client.post("/login", data={"identifier": "cook", "password": "nope-nope-1"})
    assert resp.status_code == 401
    assert "Incorrect credentials" in resp.text


def test_logout_clears_session(client):
    client.post("/register", data={"email": "cook@example.com", "username": "cook", "password": "strong-pass-1"})
    assert "Log out" in client.get("/").text
    resp = client.post("/logout", follow_redirects=False)
    assert resp.status_code == 303
    # After logout the home page shows the signed-out nav.
    home = client.get("/")
    assert "Log in" in home.text
    assert "Log out" not in home.text
