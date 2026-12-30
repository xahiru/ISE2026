from app.security import hash_token, issue_session_token


def test_session_token_has_high_entropy_and_is_not_repeated():
    first = issue_session_token()
    second = issue_session_token()
    assert first != second
    assert len(first) >= 48


def test_token_hash_is_stable_and_not_plaintext():
    token = "sample-opaque-session-token"
    digest = hash_token(token)
    assert digest == hash_token(token)
    assert digest != token
    assert len(digest) == 64
