from pathlib import Path

from graphql import build_schema, find_breaking_changes

from app.routers import graphql
from app.security import auth
from test_graphql import client, run

CONTRACT = Path(__file__).resolve().parents[3] / "contracts" / "graphql" / "catalog-public.graphql"


def public(client, query):
    return client.post("/v1/public/graphql", json={"query": query}).json()


def test_le_catalogue_se_lit_sans_jeton_mais_sans_les_archives(client):
    assert public(client, "{ products { productId } }")["data"]["products"] == [{"productId": 1}]
    run(client, "mutation { archiveProduct(productId: 1) { name } }")
    assert public(client, "{ products { productId } }")["data"]["products"] == []
    assert public(client, "{ product(productId: 1) { name } }")["data"]["product"] is None


def test_le_schema_public_n_a_aucune_mutation(client):
    body = public(client, "mutation { deleteProduct(productId: 1) }")
    assert body["data"] is None and body["errors"]
    assert public(client, "{ products(includeInactive: true) { name } }")["errors"]


def test_les_alias_en_masse_sont_refuses(client):
    query = "{ " + " ".join(f"a{i}: products {{ name }}" for i in range(20)) + " }"
    assert public(client, query)["errors"]


def test_le_client_connecte_ne_voit_pas_les_archives(client, monkeypatch):
    run(client, "mutation { archiveProduct(productId: 1) { name } }")
    monkeypatch.setattr(auth, "identify", lambda *args: auth.Caller("7", ["customer"]))
    assert run(client, "{ product(productId: 1) { name } }")["data"]["product"] is None
    assert run(client, "{ products(includeInactive: true) { name } }")["errors"][0]["extensions"]["code"] == "FORBIDDEN"
    assert run(client, "mutation { archiveProduct(productId: 1) { name } }")["errors"][0]["extensions"]["code"] == "FORBIDDEN"


def test_le_code_public_respecte_le_contrat():
    contract = build_schema(CONTRACT.read_text(encoding="utf-8"))
    code = build_schema(graphql.public_schema.as_str())
    assert find_breaking_changes(contract, code) == []
    assert find_breaking_changes(code, contract) == []
