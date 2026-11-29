from app.security import csrf_token_is_valid, get_csrf_token, hash_password, verify_password

PASSWORD = "Secret#2026"


def test_hash_uses_argon2id():
    assert hash_password(PASSWORD).startswith("$argon2id$")


def test_hash_does_not_contain_password():
    assert PASSWORD not in hash_password(PASSWORD)


def test_same_password_gets_different_hashes():
    assert hash_password(PASSWORD) != hash_password(PASSWORD)


def test_correct_password():
    assert verify_password(hash_password(PASSWORD), PASSWORD)


def test_wrong_password():
    assert not verify_password(hash_password(PASSWORD), "secret#2026")


def test_malformed_hash():
    assert not verify_password("not-a-hash", PASSWORD)


def test_csrf_token_is_stable():
    session = {}
    assert get_csrf_token(session) == get_csrf_token(session)


def test_csrf_token_validation():
    session = {}
    token = get_csrf_token(session)
    assert csrf_token_is_valid(session, token)
    assert not csrf_token_is_valid(session, token + "x")
    assert not csrf_token_is_valid(session, "")
    assert not csrf_token_is_valid({}, token)


def test_invalid_csrf_characters():
    session = {}
    token = get_csrf_token(session)
    for forged in ("ü", "çğış", token[:-1] + "é", "💥" * 43):
        assert not csrf_token_is_valid(session, forged)