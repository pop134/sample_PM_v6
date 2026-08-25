from app.core.security import (
    generate_token,
    hash_password,
    hash_token,
    sign_token,
    unsign_token,
    verify_password,
)


def test_password_round_trip():
    hashed = hash_password("s3cret-pass")
    assert hashed != "s3cret-pass"
    assert verify_password("s3cret-pass", hashed)
    assert not verify_password("wrong", hashed)


def test_hashes_are_salted_and_unique():
    assert hash_password("same") != hash_password("same")


def test_verify_rejects_garbage():
    assert not verify_password("x", "not-a-valid-hash")


def test_signed_token_round_trip():
    signed = sign_token("payload-123")
    assert unsign_token(signed) == "payload-123"


def test_tampered_token_is_rejected():
    assert unsign_token("tampered.value") is None


def test_generated_tokens_are_unique():
    assert generate_token() != generate_token()


def test_token_fingerprint_is_stable():
    token = generate_token()
    assert hash_token(token) == hash_token(token)
    assert hash_token(token) != token
