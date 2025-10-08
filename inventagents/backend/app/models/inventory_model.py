from pydantic import BaseModel, Field
from typing import Optional

class InventoryItem(BaseModel):
    sku: Optional[str] = Field(None, description="SKU opcional (si se omite se genera)")
    name: str
    quantity: int
    price: float
    description: Optional[str] = None
    location: Optional[str] = None
