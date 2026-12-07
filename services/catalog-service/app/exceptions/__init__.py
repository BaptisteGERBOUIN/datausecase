from graphql import GraphQLError


class AppError(GraphQLError):
    code = "BAD_REQUEST"

    def __init__(self, message: str):
        super().__init__(message, extensions={"code": self.code})


class UnauthorizedError(AppError):
    code = "UNAUTHENTICATED"


class ForbiddenError(AppError):
    code = "FORBIDDEN"


class ProductNotFoundError(AppError):
    code = "PRODUCT_NOT_FOUND"


class InvalidProductError(AppError):
    code = "VALIDATION_ERROR"


class ProductOrderedError(AppError):
    code = "PRODUCT_ORDERED"


class DependencyError(AppError):
    code = "DEPENDENCY_UNAVAILABLE"
