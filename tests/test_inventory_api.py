import pytest
from app import app

@pytest.fixture
def client():
    app.testing = True
    with app.test_client() as c:
        yield c

def test_get_inventory(client):
    res = client.get("/inventory")
    assert res.status_code == 200
    data = res.get_json()
    assert "items" in data
    assert "count" in data

def test_create_item(client):
    payload = {
        "barcode": "111111111",
        "price": 3.99,
        "stock": 5,
        "product": {"product_name": "Test Milk", "brands": "Test Brand"}
    }
    res = client.post("/inventory", json=payload)
    assert res.status_code == 201
    item = res.get_json()
    assert "id" in item
    assert item["barcode"] == "111111111"

def test_patch_item(client):
    create = client.post("/inventory", json={
        "barcode": "222222222",
        "price": 1.0,
        "stock": 1,
        "product": {"product_name": "Patch Item"}
    })
    item_id = create.get_json()["id"]

    res = client.patch(f"/inventory/{item_id}", json={"price": 9.99, "stock": 10})
    assert res.status_code == 200
    updated = res.get_json()
    assert updated["price"] == 9.99
    assert updated["stock"] == 10

def test_delete_item(client):
    create = client.post("/inventory", json={
        "barcode": "333333333",
        "price": 2.0,
        "stock": 2,
        "product": {"product_name": "Delete Item"}
    })
    item_id = create.get_json()["id"]

    res = client.delete(f"/inventory/{item_id}")
    assert res.status_code == 200

    res2 = client.get(f"/inventory/{item_id}")
    assert res2.status_code == 404
