from pymongo import ReturnDocument
from pymongo.collection import Collection


def find_all(collection: Collection, category: str | None, include_inactive: bool, search: str | None = None) -> list[dict]:
    query = {}
    if category:
        query["category"] = category
    if search:
        query["$text"] = {"$search": search}
    if not include_inactive:
        query["status"] = "active"
    return list(collection.find(query, {"_id": 0}).sort("product_id"))


def find_by_id(collection: Collection, product_id: int) -> dict | None:
    return collection.find_one({"product_id": product_id}, {"_id": 0})


def last_product_id(collection: Collection) -> int:
    last = collection.find_one(sort=[("product_id", -1)])
    return last["product_id"] if last else 0


def insert(collection: Collection, product: dict) -> None:
    collection.insert_one(dict(product))


def delete(collection: Collection, product_id: int) -> None:
    collection.delete_one({"product_id": product_id})


def update(collection: Collection, product_id: int, changes: dict) -> dict | None:
    return collection.find_one_and_update(
        {"product_id": product_id},
        {"$set": changes},
        projection={"_id": 0},
        return_document=ReturnDocument.AFTER,
    )
