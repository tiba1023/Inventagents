import os
from pymongo import MongoClient
try:
    uri = os.environ.get("MONGO_URL")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    print("Conexión OK. server_info:", client.server_info())
except Exception as e:
    print("ERROR:", e)