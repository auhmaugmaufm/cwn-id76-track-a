import os

from fastapi.testclient import TestClient

from server import app

client = TestClient(app)


def test_counts_from_filename(monkeypatch):
    monkeypatch.setenv("MOCK_DELAY_MS", "0")
    response = client.post(
        "/v1/detect", files={"file": ("r11_w2_p3_a.jpg", b"x", "image/jpeg")}
    )
    assert response.status_code == 200
    body = response.json()
    assert [sum(box["cls"] == cls for box in body["boxes"]) for cls in ("RBC", "WBC", "Platelets")] == [11, 2, 3]
    assert body["conf_threshold"] == 0.25
    assert body["imgsz"] == 640


def test_default_filename_counts(monkeypatch):
    monkeypatch.setenv("MOCK_DELAY_MS", "0")
    response = client.post("/v1/detect", files={"file": ("slide.jpg", b"x")})
    assert response.status_code == 200
    assert len(response.json()["boxes"]) == 14


def test_poison_always_fails(monkeypatch):
    monkeypatch.setenv("MOCK_DELAY_MS", "0")
    for attempt in (1, 2, 3):
        response = client.post(
            "/v1/detect",
            files={"file": ("r1_w1_p1_poison.jpg", b"x")},
            headers={"X-Attempt": str(attempt)},
        )
        assert response.status_code == 500


def test_fail2_uses_attempt_header(monkeypatch):
    monkeypatch.setenv("MOCK_DELAY_MS", "0")
    for attempt in (1, 2):
        response = client.post(
            "/v1/detect",
            files={"file": ("r1_w1_p1_fail2.jpg", b"x")},
            headers={"X-Attempt": str(attempt)},
        )
        assert response.status_code == 500
    response = client.post(
        "/v1/detect",
        files={"file": ("r1_w1_p1_fail2.jpg", b"x")},
        headers={"X-Attempt": "3"},
    )
    assert response.status_code == 200
