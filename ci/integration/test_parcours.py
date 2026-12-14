import uuid

from plateforme import alert_for, call, order, register, stock, wait_until


def test_la_gateway_refuse_les_inconnus():
    assert call("GET", "/v1/orders").status_code == 401
    assert call("GET", "/v1/orders", {"Authorization": "Bearer faux"}).status_code == 401
    assert call("POST", "/v1/graphql", json={"query": "{ products { name } }"}).status_code == 401


def test_le_catalogue_public_se_lit_sans_compte(catalogue):
    assert len(catalogue) > 0


def test_les_roles_limitent_les_actions(client):
    assert call("GET", "/v1/dashboard/summary", client).status_code == 403
    assert call("GET", "/v1/inventory", client).status_code == 403


def test_une_commande_payee_decremente_le_stock(admin, client, cheap):
    before = stock(admin, cheap["productId"])["quantity"]
    response = order(client, cheap["productId"], 2)
    assert response.status_code == 201
    assert response.json()["status"] == "payee"
    assert response.json()["total_cents"] == 2 * cheap["priceCents"]
    assert stock(admin, cheap["productId"])["quantity"] == before - 2


def test_la_meme_cle_ne_commande_qu_une_fois(admin, client, cheap):
    key = str(uuid.uuid4())
    before = stock(admin, cheap["productId"])["quantity"]
    first = order(client, cheap["productId"], key=key)
    second = order(client, cheap["productId"], key=key)
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json()["id"] == second.json()["id"]
    assert stock(admin, cheap["productId"])["quantity"] == before - 1


def test_un_client_ne_voit_pas_la_commande_d_un_autre(client, cheap):
    mine = order(client, cheap["productId"]).json()
    assert call("GET", f"/v1/orders/{mine['id']}", client).status_code == 200
    assert call("GET", f"/v1/orders/{mine['id']}", register()).status_code == 404


def test_paiement_refuse_le_stock_est_rendu_et_l_alerte_apparait(admin, client, expensive):
    before = stock(admin, expensive["productId"])["quantity"]
    body = order(client, expensive["productId"]).json()
    assert (body["status"], body["failure_reason"]) == ("paiement_echec", "PAYMENT_REFUSED")
    assert stock(admin, expensive["productId"])["quantity"] == before
    wait_until(lambda: alert_for(admin, body["id"]), limit=90, pause=3)


def test_stock_insuffisant_la_commande_est_annulee(admin, client, cheap):
    before = stock(admin, cheap["productId"])["quantity"]
    body = order(client, cheap["productId"], before + 1).json()
    assert body["status"] == "annulee"
    assert stock(admin, cheap["productId"])["quantity"] == before
