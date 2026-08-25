def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})


def test_new_form_requires_login(client):
    resp = client.get("/recipes/new", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_new_form_renders(client):
    _login(client)
    resp = client.get("/recipes/new")
    assert resp.status_code == 200
    assert "Create a recipe" in resp.text


def test_create_recipe_via_form(client):
    _login(client)
    resp = client.post("/recipes/new", data={
        "title": "Pancakes",
        "description": "Fluffy",
        "servings": "4",
        "ingredients": "Flour | 200 | g\nEgg | 2",
        "steps": "Mix\nFry @5",
        "is_published": "true",
    }, follow_redirects=False)
    assert resp.status_code == 303
    location = resp.headers["location"]
    assert location.startswith("/recipes/")
    detail = client.get(location)
    assert "Pancakes" in detail.text
    assert "Flour" in detail.text
    assert "Fry" in detail.text


def test_create_validation_error(client):
    _login(client)
    resp = client.post("/recipes/new", data={"title": "", "servings": "1", "ingredients": "", "steps": ""})
    assert resp.status_code == 400
