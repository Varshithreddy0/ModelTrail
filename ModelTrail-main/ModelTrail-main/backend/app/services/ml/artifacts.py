import joblib
import threading
from collections import OrderedDict
from pathlib import Path
from backend.app.core.config import settings

class ThreadSafeLRUCache:
    def __init__(self, maxsize=32):
        self.cache = OrderedDict()
        self.maxsize = maxsize
        self.lock = threading.Lock()

    def get(self, key: str):
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
                return self.cache[key]
            return None

    def put(self, key: str, value):
        with self.lock:
            self.cache[key] = value
            self.cache.move_to_end(key)
            if len(self.cache) > self.maxsize:
                self.cache.popitem(last=False)

    def invalidate(self, key: str):
        with self.lock:
            if key in self.cache:
                del self.cache[key]

    def clear(self):
        with self.lock:
            self.cache.clear()

_model_cache = ThreadSafeLRUCache(maxsize=32)

def save_model_artifact(model, experiment_id) -> str:
    """
    Serializes a trained model and saves it to the artifacts directory.
    Returns the relative path from the project root.
    """
    # Define relative path
    relative_path = f"data/models/{experiment_id}.joblib"

    # Define absolute path
    absolute_path = Path(settings.ROOT_DIR) / relative_path

    # Ensure directory exists
    absolute_path.parent.mkdir(parents=True, exist_ok=True)

    # Save the model
    joblib.dump(model, absolute_path)

    return relative_path

def load_model_artifact(model_path: str):
    """
    Loads a serialized model artifact given its relative path.
    Utilizes an in-memory thread-safe LRU cache to prevent redundant disk I/O.
    """
    cached_model = _model_cache.get(model_path)
    if cached_model is not None:
        return cached_model

    absolute_path = Path(settings.ROOT_DIR) / model_path
    model = joblib.load(absolute_path)

    _model_cache.put(model_path, model)
    return model

def remove_model_artifact(model_path: str) -> bool:
    """
    Removes a serialized model artifact safely and invalidates its cache entry.
    Returns True if removed, False otherwise.
    """
    if not model_path:
        return False

    _model_cache.invalidate(model_path)

    try:
        absolute_path = Path(settings.ROOT_DIR) / model_path
        if absolute_path.exists() and absolute_path.is_file():
            absolute_path.unlink()
            return True
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"Failed to cleanup artifact {model_path}: {e}")

    return False
