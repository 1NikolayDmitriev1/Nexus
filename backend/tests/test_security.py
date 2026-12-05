from app.core.security import hash_password, verify_password


def test_hash_is_not_plain_password():
    hashed = hash_password("qwerty123")
    assert hashed != "qwerty123"


def test_verify_password():
    hashed = hash_password("qwerty123")
    assert verify_password("qwerty123", hashed) is True
    assert verify_password("wrong-pass", hashed) is False


def test_same_password_gives_different_hashes():
    hashed_one = hash_password("qwerty123")
    hashed_two = hash_password("qwerty123")
    assert hashed_one != hashed_two
    assert verify_password("qwerty123", hashed_one) is True
    assert verify_password("qwerty123", hashed_two) is True


def test_verify_returns_false_for_garbage_hash():
    assert verify_password("qwerty123", "abc") is False
