def test_health_returns_ok(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["app"]
    assert "environment" in body


def test_ready_checks_database(client):
    resp = client.get("/api/ready")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"
