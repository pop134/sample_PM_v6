def test_home_page_renders(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "Cooking Companion" in resp.text
    # Highlights from the route context should appear on the page.
    assert "Browse and follow" in resp.text


def test_static_css_is_served(client):
    resp = client.get("/static/css/styles.css")
    assert resp.status_code == 200
