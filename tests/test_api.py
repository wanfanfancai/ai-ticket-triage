"""API 集成测试：信封、请求 ID、CRUD、筛选、错误与鉴权。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from inquiry_radar.api.app import create_app


def test_health_envelope_and_request_id(client) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "OK"
    assert body["data"]["app"]
    assert body["data"]["database"] is True
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_list_filter_and_pagination(client) -> None:
    client.app.state.container.service.seed()

    response = client.get("/api/v1/inquiries", params={"grade": "A", "status": "pending"})
    data = response.json()["data"]
    assert response.status_code == 200
    assert data["total"] == 8
    assert all(row["grade"] == "A" for row in data["items"])

    page = client.get("/api/v1/inquiries", params={"page": 2, "page_size": 10}).json()["data"]
    assert len(page["items"]) == 10
    assert page["pages"] == 3


def test_detail_includes_events(client) -> None:
    service = client.app.state.container.service
    service.seed()
    inquiry_id = service.list().items[0].id

    response = client.get(f"/api/v1/inquiries/{inquiry_id}")
    data = response.json()["data"]
    assert data["inquiry"]["id"] == inquiry_id
    assert data["events"][0]["action"] == "ingest"


def test_create_approve_and_validate(client) -> None:
    response = client.post(
        "/api/v1/inquiries",
        json={
            "subject": "LED high bay inquiry",
            "body": "We are a distributor, please quote 300 pcs LED high bay with UL/CE.",
            "from_email": "buyer@example.de",
            "company": "Beispiel GmbH",
            "country": "Germany",
            "channel": "website",
        },
    )
    assert response.status_code == 201
    row = response.json()["data"]
    assert row["status"] == "pending"
    assert row["grade"] in "ABCD"

    approved = client.post(f"/api/v1/inquiries/{row['id']}/approve", json={})
    assert approved.status_code == 200
    assert approved.json()["data"]["status"] == "approved"

    conflict = client.post(f"/api/v1/inquiries/{row['id']}/regenerate")
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "CONFLICT"

    invalid = client.post("/api/v1/inquiries", json={})
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "INVALID_ARGUMENT"


def test_not_found_envelope(client) -> None:
    response = client.get("/api/v1/inquiries/INQ-9999")
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "NOT_FOUND"
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_events_and_evaluation(client) -> None:
    client.app.state.container.service.seed()
    events = client.get("/api/v1/events", params={"limit": 5}).json()["data"]
    assert isinstance(events, list) and len(events) == 5

    evaluation = client.get("/api/v1/evaluation").json()["data"]
    assert evaluation["agreement"] == 1.0
    assert evaluation["total"] == 28


def test_api_key_guard(settings) -> None:
    application = create_app(settings.model_copy(update={"api_key": "secret-key"}))
    with TestClient(application) as guarded:
        assert guarded.get("/api/v1/inquiries").status_code == 401
        assert guarded.get("/api/v1/inquiries", headers={"X-API-Key": "secret-key"}).status_code == 200
        assert guarded.get("/api/v1/health").status_code == 200
    application.state.container.close()
