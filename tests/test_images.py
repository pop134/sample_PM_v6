from app.core.images import detect_image_type

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
GIF = b"GIF89a" + b"\x00" * 16
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 8


def test_detects_supported_types():
    assert detect_image_type(PNG) == ("image/png", "png")
    assert detect_image_type(JPEG) == ("image/jpeg", "jpg")
    assert detect_image_type(GIF) == ("image/gif", "gif")
    assert detect_image_type(WEBP) == ("image/webp", "webp")


def test_rejects_unknown_and_short():
    assert detect_image_type(b"not an image at all") is None
    assert detect_image_type(b"abc") is None
