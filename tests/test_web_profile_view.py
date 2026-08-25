def _register(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})


def test_profile_requires_login(client):
    resp = client.get("/profile", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_profile_shows_account_details(client):
    _register(client)
    resp = client.get("/profile")
    assert resp.status_code == 200
    assert "cook@example.com" in resp.text
    assert "Edit profile" in resp.text


def test_profile_shows_preferences(client):
    _register(client)
    token = client.cookies.get("session")
    client.patch(
        "/api/me/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={"display_name": "Head Cook", "preferences": {"units": "metric"}},
    )
    resp = client.get("/profile")
    assert "Head Cook" in resp.text
    assert "units" in resp.text
    assert "metric" in resp.text
