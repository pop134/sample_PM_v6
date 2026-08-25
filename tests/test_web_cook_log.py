def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _recipe(client, token):
    return client.post("/api/recipes", headers={"Authorization": f"Bearer {token}"},
                       json={"title": "Pie", "servings": 4, "is_published": True, "ingredients": [], "steps": [], "tags": []}).json()["id"]


def test_history_requires_login(client):
    resp = client.get("/cooks", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_empty_history(client):
    _login(client)
    assert "No cooks logged yet" in client.get("/cooks").text


def test_log_freeform_cook_flow(client):
    _login(client)
    resp = client.post("/cooks/new", data={"title": "Pancakes", "notes": "Fluffy"}, follow_redirects=False)
    assert resp.status_code == 303
    loc = resp.headers["location"]
    assert loc.startswith("/cooks/")
    detail = client.get(loc)
    assert "Pancakes" in detail.text
    assert "Fluffy" in detail.text
    # Appears in history
    assert "Pancakes" in client.get("/cooks").text


def test_log_cook_against_recipe(client):
    token = _login(client)
    rid = _recipe(client, token)
    form = client.get(f"/cooks/new?recipe_id={rid}")
    assert "Pie" in form.text
    resp = client.post("/cooks/new", data={"recipe_id": str(rid), "notes": "yum"}, follow_redirects=False)
    detail = client.get(resp.headers["location"])
    assert "Pie" in detail.text
    assert "View the recipe" in detail.text


def test_recipe_detail_has_log_button(client):
    token = _login(client)
    rid = _recipe(client, token)
    assert "/cooks/new?recipe_id" in client.get(f"/recipes/{rid}").text


def test_cannot_view_others_cook(client):
    _login(client, "owner")
    resp = client.post("/cooks/new", data={"title": "Secret"}, follow_redirects=False)
    cid = resp.headers["location"].rsplit("/", 1)[1]
    client.cookies.clear()
    _login(client, "other")
    assert client.get(f"/cooks/{cid}").status_code == 404
