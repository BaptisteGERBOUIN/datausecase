import pytest

import plateforme

ROOMY = 50


@pytest.fixture(scope="session")
def admin():
    return plateforme.login("admin@market.example")


@pytest.fixture(scope="session")
def client():
    return plateforme.register()


@pytest.fixture(scope="session")
def catalogue():
    return sorted(plateforme.products(), key=lambda product: product["priceCents"])


def restocked(admin, product):
    item = plateforme.stock(admin, product["productId"])
    plateforme.set_stock(admin, item, ROOMY)
    yield product
    plateforme.set_stock(admin, item, item["quantity"])


@pytest.fixture
def cheap(admin, catalogue):
    yield from restocked(admin, catalogue[0])


@pytest.fixture
def expensive(admin, catalogue):
    yield from restocked(admin, next(p for p in catalogue if p["priceCents"] > 20000))
