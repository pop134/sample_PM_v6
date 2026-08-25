def _register(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})


def test_edit_form_requires_login(client):
    resp = client.get("/profile/edit", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_edit_form_prefills_current_values(client):
    _register(client)
    token = client.cookies.get("session")
    client.patch("/api/me/profile", headers={"Authorization": f"Bearer {token}"}, json={"display_name": "Head Cook"})
    resp = client.get("/profile/edit")
    assert resp.status_code == 200
    assert "Head Cook" in resp.text


def test_edit_saves_and_redirects(client):
    _register(client)
    resp = client.post(
        "/profile/edit",
        data={"display_name": "Sous Chef", "bio": "Weekend baker", "avatar_ref": ""},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/profile"
    view = client.get("/profile")
    assert "Sous Chef" in view.text
    assert "Weekend baker" in view.text


def test_empty_fields_clear_values(client):
    _register(client)
    client.post("/profile/edit", data={"display_name": "Temp", "bio": "", "avatar_ref": ""})
    client.post("/profile/edit", data={"display_name": "", "bio": "", "avatar_ref": ""})
    view = client.get("/profile")
    # Display name cleared -> shows the placeholder dash.
    assert "Temp" not in view.text
