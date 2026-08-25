"""Lightweight image type detection from magic bytes.

Content types are decided from the file's own signature rather than a
client-supplied header, so a mislabelled or hostile upload cannot masquerade as
an image. Only the formats we accept are recognised.
"""

from __future__ import annotations

# (content_type, extension) keyed by a detector over the leading bytes.
SUPPORTED = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/gif": "gif",
    "image/webp": "webp",
}


def detect_image_type(data: bytes) -> tuple[str, str] | None:
    """Return ``(content_type, extension)`` for ``data`` or ``None`` if unknown."""

    if len(data) < 12:
        return None
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg", "jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", "png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif", "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "webp"
    return None
