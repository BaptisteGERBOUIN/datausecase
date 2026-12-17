import strawberry
from strawberry.extensions import MaxAliasesLimiter
from strawberry.fastapi import GraphQLRouter

from app.core.database import get_collection
from app.core.graphql_metrics import CountErrors
from app.exceptions import ForbiddenError
from app.schemas.product import Product, ProductInput, ProductUpdate, to_product
from app.security.auth import require_role
from app.services import catalog_service

STAFF = ("admin", "catalog_manager", "analyst", "logistics", "service_account")
READ = [require_role(*STAFF, "customer")]
WRITE = [require_role("admin", "catalog_manager")]


def is_staff(info: strawberry.Info) -> bool:
    return bool(set(info.context["caller"].roles) & set(STAFF))


def find_products(category: str | None, include_inactive: bool, search: str | None = None) -> list[Product]:
    documents = catalog_service.list_products(get_collection(), category, include_inactive, search)
    return [to_product(document) for document in documents]


def find_product(product_id: int, active_only: bool) -> Product | None:
    document = catalog_service.get_product(get_collection(), product_id)
    if document is None or (active_only and document["status"] != "active"):
        return None
    return to_product(document)


@strawberry.type
class Query:
    @strawberry.field(permission_classes=READ)
    def products(
        self,
        info: strawberry.Info,
        category: str | None = None,
        include_inactive: bool = False,
        search: str | None = None,
    ) -> list[Product]:
        if include_inactive and not is_staff(info):
            raise ForbiddenError("Les produits archivés sont réservés aux équipes internes")
        return find_products(category, include_inactive, search)

    @strawberry.field(permission_classes=READ)
    def product(self, info: strawberry.Info, product_id: int) -> Product | None:
        return find_product(product_id, active_only=not is_staff(info))


@strawberry.type(name="Query")
class PublicQuery:
    @strawberry.field
    def products(self, category: str | None = None, search: str | None = None) -> list[Product]:
        return find_products(category, include_inactive=False, search=search)

    @strawberry.field
    def product(self, product_id: int) -> Product | None:
        return find_product(product_id, active_only=True)


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=WRITE)
    def create_product(self, input: ProductInput) -> Product:
        fields = {
            "name": input.name,
            "category": input.category,
            "price_cents": input.price_cents,
            "attributes": input.attributes,
        }
        return to_product(catalog_service.create_product(get_collection(), fields))

    @strawberry.mutation(permission_classes=WRITE)
    def update_product(self, product_id: int, changes: ProductUpdate) -> Product:
        fields = {"name": changes.name, "price_cents": changes.price_cents, "attributes": changes.attributes}
        fields = {key: value for key, value in fields.items() if value is not None}
        return to_product(catalog_service.update_product(get_collection(), product_id, fields))

    @strawberry.mutation(permission_classes=WRITE)
    def archive_product(self, product_id: int) -> Product:
        return to_product(catalog_service.archive_product(get_collection(), product_id))

    @strawberry.mutation(permission_classes=WRITE)
    def delete_product(self, product_id: int) -> bool:
        catalog_service.delete_product(get_collection(), product_id)
        return True


schema = strawberry.Schema(query=Query, mutation=Mutation, extensions=[CountErrors])
router = GraphQLRouter(schema)

public_schema = strawberry.Schema(query=PublicQuery, extensions=[CountErrors, MaxAliasesLimiter(5)])
public_router = GraphQLRouter(public_schema)
