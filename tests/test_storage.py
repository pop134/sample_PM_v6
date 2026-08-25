import pytest

from app.core.storage import FileStorage, get_storage


def test_save_and_read(tmp_path):
    store = FileStorage(tmp_path)
    rel = store.save(b"hello", subdir="u1", extension="txt")
    assert rel.startswith("u1/")
    assert rel.endswith(".txt")
    assert store.read(rel) == b"hello"
    assert store.exists(rel)


def test_delete_is_idempotent(tmp_path):
    store = FileStorage(tmp_path)
    rel = store.save(b"x", subdir="u1", extension="bin")
    store.delete(rel)
    assert not store.exists(rel)
    store.delete(rel)  # no error on missing


def test_rejects_path_traversal(tmp_path):
    store = FileStorage(tmp_path)
    with pytest.raises(ValueError):
        store.read("../secret")


def test_get_storage_uses_settings(media_root):
    store = get_storage()
    rel = store.save(b"data", subdir="u2", extension="jpg")
    assert store.exists(rel)
    # File lives under the per-test media root.
    assert str(store.full_path(rel)).startswith(media_root)
