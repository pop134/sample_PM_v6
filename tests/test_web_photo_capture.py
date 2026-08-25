def _login(client):
    client.post("/register", data={"email": "c@e.com", "username": "cook", "password": "strong-pass-1"})


def test_capture_requires_login(client):
    resp = client.get("/photos/capture", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_capture_page_has_camera_elements(client):
    _login(client)
    resp = client.get("/photos/capture")
    assert resp.status_code == 200
    assert "Take a photo" in resp.text
    assert "<video" in resp.text
    assert "getUserMedia" in resp.text
    # Graceful fallback to file upload.
    assert "/photos/upload" in resp.text


def test_upload_page_links_to_capture(client):
    _login(client)
    assert "/photos/capture" in client.get("/photos/upload").text
