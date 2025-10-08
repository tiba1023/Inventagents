import os
import datetime
import json
from pymongo import MongoClient

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017/inventagents")
BACKUP_DIR = os.environ.get("BACKUP_DIR", "/backup")
RETENTION_DAYS = int(os.environ.get("RETENTION_DAYS", "7"))

os.makedirs(BACKUP_DIR, exist_ok=True)

def backup_database():
    client = MongoClient(MONGO_URL)
    db = client.get_default_database() if client.get_default_database() else client["inventagents"]
    timestamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    backup_file = os.path.join(BACKUP_DIR, f"inventagents_backup_{timestamp}.json")
    data = {}
    for coll_name in db.list_collection_names():
        data[coll_name] = []
        for doc in db[coll_name].find({}, {"_id": 0}):
            data[coll_name].append(doc)
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    print(f"✅ Backup creado en {backup_file}")
    rotate_backups()

def rotate_backups():
    # elimina backups más antiguos que RETENTION_DAYS
    now = datetime.datetime.utcnow()
    for filename in os.listdir(BACKUP_DIR):
        if filename.startswith("inventagents_backup_") and filename.endswith(".json"):
            try:
                ts = filename[len("inventagents_backup_"):-5]
                dt = datetime.datetime.strptime(ts, "%Y%m%dT%H%M%SZ")
                age = (now - dt).days
                if age > RETENTION_DAYS:
                    os.remove(os.path.join(BACKUP_DIR, filename))
                    print(f"🗑️ Eliminado backup antiguo: {filename}")
            except Exception:
                continue

if __name__ == "__main__":
    backup_database()
