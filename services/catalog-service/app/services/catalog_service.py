from pymongo.collection import Collection

from app.clients import orders_client
from app.exceptions import InvalidProductError, ProductNotFoundError, ProductOrderedError
from app.repositories import product_repository

CATEGORIES = ["casque", "enceinte", "souris", "chargeur", "cable"]


def check(fields: dict) -> None:
    if "name" in fields and not fields["name"].strip():
        raise InvalidProductError("Le nom est obligatoire")
    if "category" in fields and fields["category"] not in CATEGORIES:
        raise InvalidProductError(f"Catégorie inconnue, choisir parmi : {', '.join(CATEGORIES)}")
    if "price_cents" in fields and fields["price_cents"] < 0:
        raise InvalidProductError("Le prix ne peut pas être négatif")
    if "attributes" in fields and not isinstance(fields["attributes"], dict):
        raise InvalidProductError("attributes doit être un objet")


def list_products(collection: Collection, category: str | None, include_inactive: bool, search: str | None = None) -> list[dict]:
    return product_repository.find_all(collection, category, include_inactive, search)


def get_product(collection: Collection, product_id: int) -> dict | None:
    return product_repository.find_by_id(collection, product_id)


def create_product(collection: Collection, fields: dict) -> dict:
    check(fields)
    product = {"product_id": product_repository.last_product_id(collection) + 1, "status": "active", **fields}
    product_repository.insert(collection, product)
    return product


def update_product(collection: Collection, product_id: int, changes: dict) -> dict:
    if not changes:
        raise InvalidProductError("Aucun champ à modifier")
    check(changes)
    product = product_repository.update(collection, product_id, changes)
    if product is None:
        raise ProductNotFoundError(f"Aucun produit avec l'id {product_id}")
    return product


def archive_product(collection: Collection, product_id: int) -> dict:
    product = product_repository.update(collection, product_id, {"status": "inactive"})
    if product is None:
        raise ProductNotFoundError(f"Aucun produit avec l'id {product_id}")
    return product


def delete_product(collection: Collection, product_id: int) -> None:
    if product_repository.find_by_id(collection, product_id) is None:
        raise ProductNotFoundError(f"Aucun produit avec l'id {product_id}")
    if orders_client.is_ordered(product_id):
        raise ProductOrderedError("Ce produit a déjà été commandé : archivez-le au lieu de le supprimer")
    product_repository.delete(collection, product_id)
