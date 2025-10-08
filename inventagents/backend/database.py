import os
import logging
from pymongo import MongoClient, errors

log = logging.getLogger("inventagents.database")
log.addHandler(logging.StreamHandler())
log.setLevel(logging.INFO)

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://mongo:27017/inventagents")
_DEFAULT_TIMEOUT_MS = 5000

client = MongoClient(MONGO_URL, serverSelectionTimeoutMS=_DEFAULT_TIMEOUT_MS)

def get_db(database_name: str = None):
    """
    Devuelve la base de datos. Prioriza database_name si se pasa;
    si la URI tiene base por defecto la devuelve; en su defecto usa 'inventagents'.
    Evita evaluar la verdad del objeto Database (no implementa __bool__).
    """
    if database_name:
        return client[database_name]
    default_db = client.get_default_database()
    if default_db is not None:
        return default_db
    return client["inventagents"]

def check_connection() -> bool:
    """
    Intenta contactar al servidor MongoDB (server_info).
    Retorna True si OK, False si hay error (y lo loggea).
    """
    try:
        client.server_info()
        log.info("✅ Conexión a MongoDB OK")
        return True
    except errors.ServerSelectionTimeoutError as e:
        log.error("❌ Timeout al conectar a MongoDB: %s", e)
    except errors.OperationFailure as e:
        log.error("❌ Fallo de autenticación/operación con MongoDB: %s", e)
    except Exception as e:
        log.error("❌ Error desconocido conectando a MongoDB: %s", e)
    return False