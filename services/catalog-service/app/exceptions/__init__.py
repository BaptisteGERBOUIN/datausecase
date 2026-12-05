from graphql import GraphQLError


class AppError(GraphQLError):
    code = "BAD_REQUEST"

    def __init__(self, message: str):
        super().__init__(message, extensions={"code": self.code})


class ProductNotFoundError(AppError):
    code = "PRODUCT_NOT_FOUND"


class InvalidProductError(AppError):
    code = "VALIDATION_ERROR"
