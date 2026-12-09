import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_index(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["healthy"] is True


def test_create_and_get(client):
    resp = client.post("/api/todos", json={"title": "写周报"})
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["title"] == "写周报"
    assert body["done"] is False

    # 空标题要打回来
    resp = client.post("/api/todos", json={"title": "  "})
    assert resp.status_code == 400


def test_update_and_404(client):
    resp = client.post("/api/todos", json={"title": "临时任务"})
    tid = resp.get_json()["id"]

    resp = client.put(f"/api/todos/{tid}", json={"done": True})
    assert resp.status_code == 200
    assert resp.get_json()["done"] is True

    # 不存在的 id 返回 404
    resp = client.put("/api/todos/9999", json={"done": True})
    assert resp.status_code == 404
