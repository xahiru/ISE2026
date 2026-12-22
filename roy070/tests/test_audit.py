from app.services.audit import _digest, GENESIS_HASH


def test_audit_digest_is_stable_for_equivalent_payloads():
    first = {"event": "transfer.completed", "amount": "20.00", "nested": {"b": 2, "a": 1}}
    second = {"nested": {"a": 1, "b": 2}, "amount": "20.00", "event": "transfer.completed"}
    assert _digest(first) == _digest(second)


def test_audit_genesis_hash_is_fixed_width():
    assert GENESIS_HASH == "0" * 64
