from types import SimpleNamespace

import pytest

import api
import app
import views


def response(status, body):
    return SimpleNamespace(status_code=status, json=lambda: body)


@pytest.fixture(autouse=True)
def sessions():
    api.SESSIONS.clear()
    yield
    api.SESSIONS.clear()


def open_session(roles):
    api.SESSIONS["s"] = {"email": "x@market.example", "access": "vieux", "refresh": "r", "roles": roles}
    return "s"


def test_tout_passe_par_la_gateway(monkeypatch):
    urls = []

    def request(method, url, **kwargs):
        urls.append(url)
        return response(200, [])

    monkeypatch.setattr(api.requests, "request", request)
    api.call(open_session(["admin"]), "GET", "/v1/orders")
    assert urls == ["http://localhost:8000/v1/orders"]


def test_le_jeton_expire_est_renouvele(monkeypatch):
    def send(method, path, **kwargs):
        if path == "/v1/auth/refresh":
            return response(200, {"access_token": "neuf", "refresh_token": "r2"})
        if kwargs["headers"]["Authorization"] == "Bearer vieux":
            return response(401, {"message": "expiré"})
        return response(200, {"ok": True})

    monkeypatch.setattr(api, "send", send)
    sid = open_session(["admin"])
    assert api.call(sid, "GET", "/v1/orders") == {"ok": True}
    assert api.SESSIONS[sid]["access"] == "neuf"


def test_session_expiree_si_le_renouvellement_echoue(monkeypatch):
    monkeypatch.setattr(api, "send", lambda method, path, **kwargs: response(401, {}))
    with pytest.raises(api.SessionExpired):
        api.call(open_session(["admin"]), "GET", "/v1/orders")


@pytest.mark.parametrize("role, expected", [
    ("admin", ["overview", "orders", "catalog", "logistics", "health", "access"]),
    ("catalog_manager", ["overview", "catalog", "health"]),
    ("analyst", ["overview", "orders", "catalog", "logistics", "health"]),
    ("logistics", ["overview", "orders", "catalog", "logistics", "health"]),
])
def test_chaque_role_ne_voit_que_ses_onglets(role, expected):
    sid = open_session([role])
    layout = app.shell(api.SESSIONS[sid])
    navigation = layout.children[0].children[1]
    assert [option["value"] for option in navigation.options] == expected


def test_un_onglet_interdit_est_refuse():
    page = app.render_page("access", open_session(["analyst"]))
    assert page.children == "Accès refusé."


def test_montants_et_attributs():
    assert views.money(370689730) == "3 706 897,30 €"
    assert views.attributes_text({"autonomie_h": 30}) == "autonomie h : 30"
    assert app.cents(19.99) == 1999


def test_attributs_invalides():
    with pytest.raises(api.ApiError):
        app.parse_attributes("[1]")


def test_les_ecrans_se_construisent_meme_quand_une_source_manque():
    summary = {"today": {"orders": 0, "revenue_cents": 0, "average_basket_cents": 0}, "orders_per_hour": [],
               "stock": None, "alerts": []}
    assert len(views.overview(summary)) == 3
    assert len(views.logistics({"warehouses": None, "lake": None, "alerts": []})) == 3
