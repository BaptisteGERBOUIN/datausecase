import strawberry
from strawberry.fastapi import GraphQLRouter

from app.core.database import get_collection
from app.schemas.product import Product, ProductInput, ProductUpdate, to_product
from app.services import catalog_service


@strawberry.type
class Query:
    @strawberry.field
    def products(self, category: str | None = None, include_inactive: bool = False) -> list[Product]:
        documents = catalog_service.list_products(get_collection(), category, include_inactive)
        return [to_product(document) for document in documents]

    @strawberry.field
    def product(self, product_id: int) -> Product | None:
        document = catalog_service.get_product(get_collection(), product_id)
        return to_product(document) if document else None


@strawberry.type
class Mutation:
    @strawberry.mutation
    def create_product(self, input: ProductInput) -> Product:
        fields = {
            "name": input.name,
            "category": input.category,
            "price_cents": input.price_cents,
            "attributes": input.attributes,
        }
        return to_product(catalog_service.create_product(get_collection(), fields))

    @strawberry.mutation
    def update_product(self, product_id: int, changes: ProductUpdate) -> Product:
        fields = {"name": changes.name, "price_cents": changes.price_cents, "attributes": changes.attributes}
        fields = {key: value for key, value in fields.items() if value is not None}
        return to_product(catalog_service.update_product(get_collection(), product_id, fields))

    @strawberry.mutation
    def archive_product(self, product_id: int) -> Product:
        return to_product(catalog_service.archive_product(get_collection(), product_id))


schema = strawberry.Schema(query=Query, mutation=Mutation)
router = GraphQLRouter(schema)
