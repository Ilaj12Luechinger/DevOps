import datetime

import pytest


def test_health_ready_index(client, seeded):
    assert client.get("/health").get_json() == {"status": "ok", "version": "1.2.3"}
    assert client.get("/").status_code == 200


def test_ready(client, seeded, monkeypatch):
    monkeypatch.setattr(seeded, "healthy", lambda: True, raising=False)
    assert client.get("/ready").status_code == 200
    monkeypatch.setattr(seeded, "healthy", lambda: False, raising=False)
    assert client.get("/ready").status_code == 503


def test_ready_with_real_repository(client):
    assert client.get("/ready").status_code == 200


def test_user_crud(client):
    created = client.post("/users", json={"username": "bob"})
    assert created.status_code == 201
    uid = created.get_json()["id"]
    assert len(client.get("/users").get_json()) == 2
    assert client.get(f"/users/{uid}").get_json()["username"] == "bob"
    updated = client.put("/users", json={"user_id": uid, "username": "rob"})
    assert updated.get_json()["username"] == "rob"
    assert client.delete(f"/users/{uid}").status_code == 200
    assert client.delete(f"/users/{uid}").status_code == 404


def test_category_crud(client):
    cid = client.post("/categories", json={"title": "rent"}).get_json()["id"]
    assert len(client.get("/categories").get_json()) == 2
    assert client.get(f"/categories/{cid}").status_code == 200
    updated = client.put("/categories", json={"category_id": cid, "title": "home"})
    assert updated.get_json()["title"] == "home"
    assert client.delete(f"/categories/{cid}").status_code == 200
    assert client.delete(f"/categories/{cid}").status_code == 404


def test_budget_crud(client):
    body = {"user_id": 1, "category_id": 1, "budget": 100}
    query = "/budgets?user_id=1&category_id=1"
    assert client.post("/budgets", json=body).status_code == 201
    assert client.post("/budgets", json=body).status_code == 409
    assert client.get(query).get_json()["budget"] == 100
    assert len(client.get("/budgets?user_id=1").get_json()) == 1
    assert client.put("/budgets", json={**body, "budget": 5}).get_json()["budget"] == 5
    assert client.delete(query).status_code == 200
    assert client.delete(query).status_code == 404
    assert client.get(query).status_code == 404


def test_purchases_and_report(client):
    body = {"user_id": 1, "category_id": 1, "amount": 10.10}
    first = client.post("/purchases", json=body)
    assert first.status_code == 201
    client.post("/purchases", json={**body, "amount": 0.20})
    pid = first.get_json()["id"]

    assert len(client.get("/purchases?user_id=1").get_json()) == 2
    assert len(client.get("/purchases?user_id=1&category_id=1").get_json()) == 2
    assert client.get(f"/purchases?user_id=1&purchase_id={pid}").status_code == 200

    now = datetime.datetime.now()
    report = client.get(f"/reports/spending?user_id=1&year={now.year}&month={now.month}").get_json()
    assert report[0]["summedSpending"] == 10.3

    updated = client.put("/purchases", json={"user_id": 1, "purchase_id": pid, "amount": 3})
    assert updated.get_json()["amount"] == 3
    assert client.delete(f"/purchases/{pid}?user_id=1").status_code == 200
    assert client.delete(f"/purchases/{pid}?user_id=1").status_code == 404


@pytest.mark.parametrize(
    "method,url,body,status",
    [
        ("post", "/users", None, 400),
        ("post", "/users", [1], 400),
        ("post", "/users", {"username": " "}, 400),
        ("post", "/users", {"username": "ALICE"}, 409),
        ("put", "/users", {"username": "x"}, 400),
        ("put", "/users", {"user_id": True, "username": "x"}, 400),
        ("put", "/users", {"user_id": "abc", "username": "x"}, 400),
        ("get", "/users/99", None, 404),
        ("post", "/categories", {"title": "FOOD"}, 409),
        ("get", "/categories/99", None, 404),
        ("post", "/budgets", {"user_id": 1, "category_id": 1}, 400),
        ("post", "/budgets", {"user_id": 1, "category_id": 1, "budget": "a"}, 400),
        ("post", "/budgets", {"user_id": 1, "category_id": 1, "budget": False}, 400),
        ("post", "/purchases", {"user_id": 1, "category_id": 1, "amount": -5}, 400),
        ("post", "/purchases", {"user_id": 9, "category_id": 1, "amount": 5}, 404),
        ("get", "/purchases", None, 400),
        ("get", "/purchases?user_id=x", None, 400),
        ("get", "/purchases?user_id=1&purchase_id=9", None, 404),
        ("get", "/reports/spending?user_id=1&year=2026&month=13", None, 400),
    ],
)
def test_bad_requests(client, method, url, body, status):
    response = getattr(client, method)(url, json=body)
    assert response.status_code == status
    assert "error" in response.get_json()


def test_infinite_id_is_rejected(client):
    response = client.put(
        "/users", data='{"user_id": Infinity, "username": "x"}', content_type="application/json"
    )
    assert response.status_code == 400


def test_cannot_delete_another_users_purchase(client, seeded):
    seeded.add_user("bob")
    pid = seeded.add_purchase(1, 1, 5).id
    assert client.delete(f"/purchases/{pid}?user_id=2").status_code == 404
    assert client.delete(f"/purchases/{pid}").status_code == 400
    assert len(seeded.list_purchases(1)) == 1


def test_amount_rounding_to_zero_is_rejected(client):
    body = {"user_id": 1, "category_id": 1, "amount": 0.001}
    assert client.post("/purchases", json=body).status_code == 400
