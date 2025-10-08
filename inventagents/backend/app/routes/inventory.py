from fastapi import APIRouter, HTTPException
from backend.app.models.inventory_model import InventoryItem
import backend.database as db
from datetime import datetime

router = APIRouter(prefix="/inventory", tags=["Inventory"])

def _get_collection():
    database = db.get_db()
    return database["inventory"]

@router.post("/", status_code=201)
def add_item(item: InventoryItem):
    collection = _get_collection()
    payload = item.model_dump()
    if not payload.get("sku"):
        payload["sku"] = f'{payload["name"].upper().replace(" ","_")}_{int(datetime.utcnow().timestamp())}'
    collection.insert_one(payload)
    return {"message": "Item agregado exitosamente", "sku": payload["sku"]}

@router.get("/")
def list_items():
    collection = _get_collection()
    items = list(collection.find({}, {"_id": 0}))
    return {"count": len(items), "items": items}

@router.get("/{sku}")
def get_item(sku: str):
    collection = _get_collection()
    item = collection.find_one({"sku": sku}, {"_id": 0})
    if not item:
        raise HTTPException(status_code=404, detail="Item no encontrado")
    return item
