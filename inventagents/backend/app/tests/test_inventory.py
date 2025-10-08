from fastapi.testclient import TestClient
from backend.main import app as fastapi_app
import pytest

client = TestClient(fastapi_app)

class FakeCollection:
    def __init__(self):
        self.docs = []

    def insert_one(self, doc):
        self.docs.append(dict(doc))
        class Res: inserted_id = None
        return Res()

    def find(self, query=None, projection=None):
        query = query or {}
        for doc in list(self.docs):
            match = True
            for k, v in query.items():
                if doc.get(k) != v:
                    match = False
                    break
            if match:
                # emulate projection that excludes _id if requested
                out = dict(doc)
                if projection and projection.get("_id") == 0 and "_id" in out:
                    out.pop("_id", None)
                yield out

    def find_one(self, query, projection=None):
        for doc in self.docs:
            match = True
            for k, v in query.items():
                if doc.get(k) != v:
                    match = False
                    break
            if match:
                out = dict(doc)
                if projection and projection.get("_id") == 0 and "_id" in out:
                    out.pop("_id", None)
                return out
        return None

class FakeDB:
    def __init__(self, coll):
        self._coll = coll
    def __getitem__(self, name):
        return self._coll

@pytest.fixture
def fake_db(monkeypatch):
    fake_coll = FakeCollection()
    fake_db = FakeDB(fake_coll)
    # parchea backend.database.get_db para devolver la DB falsa
    import backend.database as dbmod
    monkeypatch.setattr(dbmod, "get_db", lambda: fake_db)
    return fake_coll

def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert "INVENTAGENTS" in r.json().get("message", "")

def test_add_and_get_item(fake_db):
    payload = {"name": "Test Product", "quantity": 5, "price": 10.0}
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert "sku" in data
    sku = data["sku"]

    r2 = client.get(f"/inventory/{sku}")
    assert r2.status_code == 200
    assert r2.json()["name"] == payload["name"]

def test_list_items(fake_db):
    p1 = {"name": "P1", "quantity": 1, "price": 1.0}
    p2 = {"name": "P2", "quantity": 2, "price": 2.0}
    r1 = client.post("/inventory/", json=p1)
    r2 = client.post("/inventory/", json=p2)
    assert r1.status_code == 201
    assert r2.status_code == 201

    rl = client.get("/inventory/")
    assert rl.status_code == 200
    body = rl.json()
    assert body["count"] >= 2
    names = [it["name"] for it in body["items"]]
    assert "P1" in names and "P2" in names

def test_get_item_not_found(fake_db):
    r = client.get("/inventory/SKU_INEXISTENTE_12345")
    assert r.status_code == 404

def test_add_item_with_custom_sku(fake_db):
    payload = {"sku": "CUSTOM_SKU_1", "name": "Custom Product", "quantity": 2, "price": 5.0}
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 201
    body = r.json()
    assert body.get("sku") == "CUSTOM_SKU_1"
    # verify stored in fake collection
    stored = fake_db.find_one({"sku": "CUSTOM_SKU_1"})
    assert stored is not None
    assert stored["name"] == "Custom Product"
    assert stored["quantity"] == 2
    assert stored["price"] == 5.0

def test_generated_sku_format(fake_db):
    payload = {"name": "My Product", "quantity": 1, "price": 1.0}
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 201
    sku = r.json().get("sku", "")
    # expected format: NAME_WITHOUT_SPACES_TIMESTAMP
    assert sku.startswith("MY_PRODUCT_")
    tail = sku.split("_")[-1]
    assert tail.isdigit()

def test_add_invalid_payload_returns_422():
    # missing required 'price' field should produce validation error
    payload = {"name": "No Price", "quantity": 1}
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 422

def test_duplicate_sku_allowed_and_list_counts(fake_db):
    payload = {"sku": "DUP_SKU", "name": "DUP", "quantity": 1, "price": 1.0}
    r1 = client.post("/inventory/", json=payload)
    r2 = client.post("/inventory/", json=payload)
    assert r1.status_code == 201
    assert r2.status_code == 201

    rl = client.get("/inventory/")
    assert rl.status_code == 200
    items = rl.json().get("items", [])
    dup_count = sum(1 for it in items if it.get("sku") == "DUP_SKU")
    assert dup_count >= 2

def test_list_items_excludes__id(fake_db):
    payload = {"name": "NoID", "quantity": 1, "price": 1.0, "_id": "SHOULD_BE_IGNORED"}
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 201
    rl = client.get("/inventory/")
    assert rl.status_code == 200
    items = rl.json().get("items", [])
    assert all("_id" not in it for it in items)

def test_optional_fields_are_stored(fake_db):
    payload = {
        "name": "WithOptional",
        "quantity": 3,
        "price": 9.99,
        "description": "Desc",
        "location": "Shelf A"
    }
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 201
    sku = r.json()["sku"]
    r2 = client.get(f"/inventory/{sku}")
    assert r2.status_code == 200
    item = r2.json()
    assert item.get("description") == "Desc"
    assert item.get("location") == "Shelf A"

def test_invalid_field_types_return_422():
    payload = {"name": "BadType", "quantity": 1, "price": "not-a-float"}
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 422

def test_large_values_are_supported(fake_db):
    payload = {"name": "BigNums", "quantity": 10**9, "price": 1e12}
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 201
    sku = r.json()["sku"]
    stored = fake_db.find_one({"sku": sku})
    assert stored is not None
    assert stored["quantity"] == 10**9
    assert stored["price"] == 1e12

def test_get_item_response_has_no__id(fake_db):
    payload = {"name": "CheckID", "quantity": 2, "price": 2.0, "_id": "X"}
    r = client.post("/inventory/", json=payload)
    assert r.status_code == 201
    sku = r.json()["sku"]
    r2 = client.get(f"/inventory/{sku}")
    assert r2.status_code == 200
    assert "_id" not in r2.json()