from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, seed, tools_client
from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    bind = db.make_engine("sqlite:///" + str(tmp_path / "allocation.db"))
    seed.seed(bind)
    monkeypatch.setattr(tools_client, "send", lambda tool, payload: pytest.fail(tool))
    with TestClient(create_app(bind)) as api:
        yield api
    bind.dispose()


def buy(api, qty=1, employee="E01", item="replacement laptop", amount=70000):
    return api.post("/requests", headers={"X-User-Id": employee}, json={
        "raw_text": f"Purchase {qty} {item} for INR {amount} from TechNova Systems.",
        "item": item, "quantity": qty, "estimated_cost": amount, "vendor": "V02"})


def allocation(api, dept="Engineering", item="laptop"):
    return api.get("/allocation", params={"department": dept, "item": item}).json()


def test_shared_cap_and_rollback(client):
    assert allocation(client)["remaining"] == 2
    assert buy(client, 3).status_code == 409
    assert allocation(client)["reserved"] == 0
    assert buy(client).status_code == 200
    over = buy(client, 2, "E02", "LAPTOPS", 140000)
    assert over.status_code == 409 and over.json()["error"] == "allocation_limit"
    assert over.json()["detail"]["allocation"]["remaining"] == 1
    assert buy(client, 1, "E02", "Laptop", 75000).status_code == 200
    assert allocation(client, item="replacement laptop")["remaining"] == 0
    assert buy(client, 1, "E02", "laptop", 77000).status_code == 409
    assert len(client.get("/requests?intent=purchase").json()) == 2
    assert allocation(client, "Operations")["remaining"] == 2
    assert buy(client, 2, "E03", "laptops", 140000).status_code == 200
    assert allocation(client, "Operations")["remaining"] == 0
    for item in ("monitor", "laptop stand", "bag for laptop"):
        assert allocation(client, item=item)["limit"] is None


def test_duplicate_does_not_reserve_twice(client):
    first = buy(client, 2)
    assert first.status_code == 200
    repeat = buy(client, 2)
    assert repeat.json()["original_request_id"] == first.json()["request_id"]
    assert allocation(client)["reserved"] == 2


def test_rejection_releases_quantity(client):
    result = buy(client, 2).json()
    steps = {s["key"]: s for s in result["steps"]}
    for key, action, data in [("quote_collection", "complete", {"quotes_received": 2}),
                              ("budget_check", "complete", {}),
                              ("approval_1", "reject", {})]:
        step = steps[key]
        response = client.post(f"/steps/{step['id']}/{action}", json={
            "actor_id": step["owner_user_id"], "reason": "Reviewed", "data": data})
        assert response.status_code == 200, response.text
    assert response.json()["status"] == "REJECTED"
    assert allocation(client)["remaining"] == 2


def test_competing_submissions_for_final_unit(client):
    assert buy(client).status_code == 200
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda cost: buy(client, amount=cost), [71000, 72000]))
    assert sorted(r.status_code for r in results) == [200, 409]
    assert allocation(client)["reserved"] == 2
