from fastapi import FastAPI
from backend.app.routes import inventory
from contextlib import asynccontextmanager
from backend.database import check_connection

@asynccontextmanager
async def lifespan(app):
    check_connection()
    yield

app = FastAPI(title="Inventagents API MVP", lifespan=lifespan)

app.include_router(inventory.router)

@app.get("/")
def root():
    return {"message": "INVENTAGENTS MVP funcionando 🚀"}

@app.get("/health")
def health():
    ok = check_connection()
    return {"mongo": "ok" if ok else "down"}
