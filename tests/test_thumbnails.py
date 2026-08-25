import io

from PIL import Image

from app.core.security import hash_password
from app.models import MediaAsset, User
from app.core.storage import get_storage
from app.services.thumbnails import generate_thumbnail, thumbnail_path


def _png_bytes(w=600, h=400, color=(200, 100, 50)):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, format="PNG")
    return buf.getvalue()


def _owner(db_session):
    u = User(email="cook@example.com", username="cook", password_hash=hash_password("strong-pass-1"))
    db_session.add(u); db_session.commit(); db_session.refresh(u)
    return u


def _store_asset(db_session, owner, data):
    store = get_storage()
    rel = store.save(data, subdir=str(owner.id), extension="png")
    asset = MediaAsset(owner_id=owner.id, stored_path=rel, content_type="image/png", byte_size=len(data))
    db_session.add(asset); db_session.commit(); db_session.refresh(asset)
    return asset


def test_thumbnail_path_derivation():
    assert thumbnail_path("3/abc.png") == "3/abc.thumb.jpg"


def test_generate_thumbnail_sets_dimensions_and_flag(db_session):
    owner = _owner(db_session)
    asset = _store_asset(db_session, owner, _png_bytes(600, 400))
    assert generate_thumbnail(db_session, asset) is True
    assert asset.width == 600 and asset.height == 400
    assert asset.has_thumbnail is True
    store = get_storage()
    assert store.exists(thumbnail_path(asset.stored_path))
    # Thumbnail is bounded to the max edge.
    thumb = Image.open(io.BytesIO(store.read(thumbnail_path(asset.stored_path))))
    assert max(thumb.size) <= 320


def test_generate_thumbnail_handles_bad_image(db_session):
    owner = _owner(db_session)
    asset = _store_asset(db_session, owner, b"\x89PNG\r\n\x1a\n" + b"\x00" * 40)
    assert generate_thumbnail(db_session, asset) is False
    assert asset.has_thumbnail is False


def test_upload_generates_thumbnail(client):
    client.post("/api/auth/register", json={"email": "c@e.com", "username": "cook", "password": "strong-pass-1"})
    token = client.post("/api/auth/login", json={"identifier": "cook", "password": "strong-pass-1"}).json()["access_token"]
    resp = client.post("/api/media", headers={"Authorization": f"Bearer {token}"},
                       files={"file": ("real.png", io.BytesIO(_png_bytes(500, 250)), "image/png")})
    body = resp.json()
    assert body["has_thumbnail"] is True
    assert body["width"] == 500 and body["height"] == 250
