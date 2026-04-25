import json
import os
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

MONGO_URI = "mongodb+srv://svljyothikanookala_db_user:Jyothika2406@cluster0.xkebkzo.mongodb.net/?appName=Cluster0"
DB_NAME   = "product_reviews"
COL_NAME  = "analysis_cache"


class DatabaseManager:
    """MongoDB Atlas cache with file-based fallback."""

    def __init__(self):
        self.collection = None
        self._connect_mongo()
        if self.collection is None:
            self._setup_file_cache()

    # ------------------------------------------------------------------ #
    def _connect_mongo(self):
        try:
            from pymongo import MongoClient
            client = MongoClient(
                MONGO_URI,
                serverSelectionTimeoutMS=6000,
                connectTimeoutMS=6000,
                socketTimeoutMS=6000,
                tls=True,
                tlsAllowInvalidCertificates=True,   # handles SSL issues on some networks
            )
            client.server_info()
            db = client[DB_NAME]
            self.collection = db[COL_NAME]
            self.collection.create_index("product_key")
            logger.info("✅ Connected to MongoDB Atlas")
        except Exception as e:
            logger.warning(f"MongoDB Atlas unavailable ({e}). Using file cache.")
            self.collection = None

    def _setup_file_cache(self):
        os.makedirs("cache", exist_ok=True)

    # ------------------------------------------------------------------ #
    def _key(self, product_input: str) -> str:
        return product_input.lower().strip().replace(" ", "_").replace("/", "_")[:80]

    # ------------------------------------------------------------------ #
    def cache_result(self, product_input: str, result: dict) -> bool:
        key = self._key(product_input)
        expires = datetime.now() + timedelta(hours=24)
        try:
            # Make result JSON-safe before storing
            safe_result = self._make_serializable(result)
            if self.collection is not None:
                self.collection.replace_one(
                    {"product_key": key},
                    {"product_key": key, "product_input": product_input,
                     "analysis_result": safe_result, "timestamp": datetime.now(),
                     "expires_at": expires},
                    upsert=True,
                )
            else:
                doc = {"product_key": key, "product_input": product_input,
                       "analysis_result": safe_result,
                       "timestamp": datetime.now().isoformat(),
                       "expires_at": expires.isoformat()}
                with open(f"cache/{key}.json", "w") as f:
                    json.dump(doc, f, indent=2, default=str)
            logger.info(f"Cached result for: {product_input}")
            return True
        except Exception as e:
            logger.error(f"Cache write error: {e}")
            return False

    def _make_serializable(self, obj):
        """Recursively convert non-serializable types to strings."""
        if isinstance(obj, dict):
            return {k: self._make_serializable(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self._make_serializable(i) for i in obj]
        if isinstance(obj, datetime):
            return obj.isoformat()
        return obj

    def get_cached_result(self, product_input: str):
        key = self._key(product_input)
        try:
            if self.collection is not None:
                doc = self.collection.find_one(
                    {"product_key": key, "expires_at": {"$gt": datetime.now()}}
                )
                if doc:
                    logger.info(f"Cache hit (MongoDB): {product_input}")
                    return doc["analysis_result"]
            else:
                path = f"cache/{key}.json"
                if os.path.exists(path):
                    with open(path) as f:
                        doc = json.load(f)
                    if datetime.fromisoformat(doc["expires_at"]) > datetime.now():
                        logger.info(f"Cache hit (file): {product_input}")
                        return doc["analysis_result"]
                    os.remove(path)
        except Exception as e:
            logger.error(f"Cache read error: {e}")
        return None

    def clear_cache(self, product_input: str = None) -> bool:
        try:
            if self.collection is not None:
                if product_input:
                    self.collection.delete_one({"product_key": self._key(product_input)})
                else:
                    self.collection.delete_many({})
            else:
                if product_input:
                    path = f"cache/{self._key(product_input)}.json"
                    if os.path.exists(path):
                        os.remove(path)
                else:
                    for f in os.listdir("cache"):
                        if f.endswith(".json"):
                            os.remove(f"cache/{f}")
            return True
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
            return False

    def get_cache_stats(self) -> dict:
        try:
            if self.collection is not None:
                total   = self.collection.count_documents({})
                active  = self.collection.count_documents({"expires_at": {"$gt": datetime.now()}})
                return {"storage_type": "mongodb_atlas", "total_entries": total,
                        "active_entries": active, "expired_entries": total - active}
            else:
                files  = [f for f in os.listdir("cache") if f.endswith(".json")]
                active = 0
                for fn in files:
                    try:
                        with open(f"cache/{fn}") as f:
                            doc = json.load(f)
                        if datetime.fromisoformat(doc["expires_at"]) > datetime.now():
                            active += 1
                    except Exception:
                        pass
                return {"storage_type": "file", "total_entries": len(files),
                        "active_entries": active, "expired_entries": len(files) - active}
        except Exception as e:
            return {"error": str(e)}
