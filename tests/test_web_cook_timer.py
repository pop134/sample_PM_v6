def _login(client, username="cook"):
    client.post("/register", data={"email": f"{username}@example.com", "username": username, "password": "strong-pass-1"})
    return client.cookies.get("session")


def _create(client, token):
    payload = {
        "title": "Bread", "servings": 1, "is_published": True, "ingredients": [], "tags": [],
        "steps": [{"instruction": "Bake it", "duration_seconds": 1800}, {"instruction": "Cool"}],
    }
    return client.post("/api/recipes", headers={"Authorization": f"Bearer {token}"}, json=payload).json()["id"]


def test_timer_widget_present_for_timed_step(client):
    token = _login(client)
    rid = _create(client, token)
    resp = client.get(f"/recipes/{rid}/cook")
    assert 'class="cook-timer-widget"' in resp.text
    assert 'data-seconds="1800"' in resp.text
    assert "30:00" in resp.text
    assert "Start timer" in resp.text


def test_no_timer_widget_for_untimed_step(client):
    token = _login(client)
    rid = _create(client, token)
    client.get(f"/recipes/{rid}/cook")
    resp = client.post(f"/recipes/{rid}/cook/advance", follow_redirects=True)
    assert "Cool" in resp.text
    assert 'class="cook-timer-widget"' not in resp.text
