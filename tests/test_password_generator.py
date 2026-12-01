"""The password manager's generator (ike/passwords.py generate_password): the length asked, a character
of every kind chosen, and every character from the system's random source (secrets), never from a
predictable generator. Since 2026-12-01 it also tells the AUTOMAT drill "python" (a release of Python
without secrets.choice) whether the generator still works."""

import string

import pytest

passwords = pytest.importorskip("ike.passwords")


@pytest.mark.parametrize("length", [4, 12, 20, 64])
def test_the_length_and_every_kind(length):
    for _ in range(20):
        pw = passwords.generate_password(length)
        assert len(pw) == max(length, 4)
        for pool in (string.ascii_lowercase, string.ascii_uppercase, string.digits):
            assert any(c in pool for c in pw), pw
        assert any(not c.isalnum() for c in pw), pw


def test_only_the_kinds_asked():
    for _ in range(20):
        pw = passwords.generate_password(16, upper=False, digits=False, symbols=False)
        assert len(pw) == 16 and set(pw) <= set(string.ascii_lowercase)


def test_never_the_same_twice():
    assert len({passwords.generate_password(20) for _ in range(200)}) == 200


def test_from_the_systems_random_source(monkeypatch):
    """A seeded or module-level generator of the random module would make passwords predictable."""
    import random
    calls = []
    monkeypatch.setattr(random, "choice", lambda seq: calls.append(seq) or seq[0])
    pw = passwords.generate_password(20)
    assert not calls and len(set(pw)) > 5
