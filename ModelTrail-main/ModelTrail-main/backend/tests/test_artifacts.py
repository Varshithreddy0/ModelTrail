import pytest
from unittest import mock
from backend.app.services.ml.artifacts import (
    load_model_artifact,
    remove_model_artifact,
    _model_cache
)

@pytest.fixture(autouse=True)
def clear_cache():
    """Clear the LRU cache before and after each test to ensure isolation."""
    _model_cache.clear()
    yield
    _model_cache.clear()

def test_cache_first_load_calls_joblib():
    """Test that the first load of a model calls joblib.load()."""
    with mock.patch("backend.app.services.ml.artifacts.joblib.load") as mock_load:
        mock_load.return_value = "dummy_model"
        model = load_model_artifact("dummy/path.joblib")

        assert model == "dummy_model"
        mock_load.assert_called_once()

def test_cache_reuse_for_repeated_loads():
    """Test that repeated loads of the same model path reuse the cached object."""
    with mock.patch("backend.app.services.ml.artifacts.joblib.load") as mock_load:
        mock_load.return_value = {"model": "dummy"}

        # First load
        model1 = load_model_artifact("dummy/path2.joblib")
        # Second load
        model2 = load_model_artifact("dummy/path2.joblib")

        # Must be the exact same object in memory
        assert model1 is model2
        # joblib.load should only be called once
        mock_load.assert_called_once()

def test_different_paths_cached_independently():
    """Test that different model paths are cached independently."""
    with mock.patch("backend.app.services.ml.artifacts.joblib.load") as mock_load:
        mock_load.side_effect = ["model_a", "model_b"]

        model_a = load_model_artifact("dummy/path_a.joblib")
        model_b = load_model_artifact("dummy/path_b.joblib")

        assert model_a == "model_a"
        assert model_b == "model_b"
        assert mock_load.call_count == 2

        # Loading them again should hit cache, not increase call_count
        load_model_artifact("dummy/path_a.joblib")
        load_model_artifact("dummy/path_b.joblib")
        assert mock_load.call_count == 2

def test_lru_eviction_exceeds_maxsize():
    """Test LRU eviction when the cache exceeds 32 entries."""
    with mock.patch("backend.app.services.ml.artifacts.joblib.load") as mock_load:
        mock_load.return_value = "dummy"

        # Fill cache to exactly maxsize (32)
        for i in range(32):
            load_model_artifact(f"dummy/path_{i}.joblib")

        assert len(_model_cache.cache) == 32

        # Load one more to trigger eviction
        load_model_artifact("dummy/path_32.joblib")

        assert len(_model_cache.cache) == 32

        # The oldest entry (path_0) should be evicted
        assert "dummy/path_0.joblib" not in _model_cache.cache
        assert "dummy/path_32.joblib" in _model_cache.cache

def test_remove_artifact_invalidates_cache():
    """Test that remove_model_artifact() invalidates the corresponding cache entry."""
    with mock.patch("backend.app.services.ml.artifacts.joblib.load") as mock_load:
        with mock.patch("backend.app.services.ml.artifacts.Path.exists", return_value=True), \
             mock.patch("backend.app.services.ml.artifacts.Path.is_file", return_value=True), \
             mock.patch("backend.app.services.ml.artifacts.Path.unlink") as mock_unlink:

            mock_load.return_value = "model_to_delete"

            # 1. Load to cache it
            load_model_artifact("dummy/path_delete.joblib")
            assert "dummy/path_delete.joblib" in _model_cache.cache
            assert mock_load.call_count == 1

            # 2. Remove artifact
            remove_model_artifact("dummy/path_delete.joblib")

            # 3. Assert removed from cache
            assert "dummy/path_delete.joblib" not in _model_cache.cache
            mock_unlink.assert_called_once()

            # 4. Load again, should call joblib.load again
            load_model_artifact("dummy/path_delete.joblib")
            assert mock_load.call_count == 2

def test_missing_artifact_behavior():
    """Test missing artifact behavior preserves existing exceptions."""
    # We do not mock joblib.load here, allowing it to naturally fail
    # when loading a non-existent file.
    with pytest.raises(FileNotFoundError):
        load_model_artifact("non_existent_path_999.joblib")

    # Ensure it wasn't cached
    assert "non_existent_path_999.joblib" not in _model_cache.cache
