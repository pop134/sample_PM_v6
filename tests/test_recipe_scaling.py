def _login(client, username="cook"):
    client.post("/api/auth/register", json={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.post("/api/auth/login", json={"identifier": username, "password": "strong-pass-1"}).json()["access_token"]


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _create(client, token):
    payload = {
        "title": "Cake", "servings": 2, "is_published": True,
        "ingredients": [
            {"name": "Flour", "quantity": 200, "unit": "g"},
            {"name": "Milk", "quantity": 1, "unit": "cup"},
            {"name": "Egg", "quantity": 2, "unit": None},
        ],
        "steps": [{"instruction": "Mix"}],
        "tags": [],
    }
    return client.post("/api/recipes", headers=_auth(token), json=payload).json()["id"]


def test_scale_up_multiplies_quantities(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.get(f"/api/recipes/{rid}/scaled?servings=4")
    assert resp.status_code == 200
    body = resp.json()
    assert body["servings"] == 4
    by_name = {i["name"]: i for i in body["ingredients"]}
    assert by_name["Flour"]["quantity"] == 400
    assert by_name["Egg"]["quantity"] == 4
    assert by_name["Egg"]["unit"] is None


def test_scale_with_metric_conversion(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.get(f"/api/recipes/{rid}/scaled?servings=2&system=metric")
    by_name = {i["name"]: i for i in resp.json()["ingredients"]}
    # 1 cup -> ml at same servings.
    assert by_name["Milk"]["unit"] == "ml"
    assert abs(by_name["Milk"]["quantity"] - 236.59) < 0.1


def test_invalid_system_rejected(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.get(f"/api/recipes/{rid}/scaled?servings=2&system=nautical")
    assert resp.status_code == 422


def test_scaled_respects_visibility(client):
    author = _login(client, "author")
    payload = {"title": "Secret", "servings": 1, "is_published": False, "ingredients": [], "steps": [], "tags": []}
    rid = client.post("/api/recipes", headers=_auth(author), json=payload).json()["id"]
    assert client.get(f"/api/recipes/{rid}/scaled?servings=2").status_code == 404
