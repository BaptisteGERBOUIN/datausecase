import pytest

from app.security import auth


@pytest.fixture(autouse=True)
def connected_as_admin(request, monkeypatch):
    if not request.module.__name__.endswith("test_security"):
        monkeypatch.setattr(auth, "identify", lambda *args: auth.Caller("test", ["admin"]))
