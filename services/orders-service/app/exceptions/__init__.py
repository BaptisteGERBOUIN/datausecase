from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.resilience import DependencyUnavailable


class AppError(Exception):
    status_code = 400
    code = "BAD_REQUEST"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class OrderNotFoundError(AppError):
    status_code = 404
    code = "ORDER_NOT_FOUND"


class CustomerNotFoundError(AppError):
    status_code = 404
    code = "CUSTOMER_NOT_FOUND"


class CustomerRequiredError(AppError):
    status_code = 422
    code = "CUSTOMER_REQUIRED"


class ProductNotFoundError(AppError):
    status_code = 404
    code = "PRODUCT_NOT_FOUND"


class ProductUnavailableError(AppError):
    status_code = 409
    code = "PRODUCT_UNAVAILABLE"


class IdempotencyConflictError(AppError):
    status_code = 409
    code = "IDEMPOTENCY_CONFLICT"


class InvalidTransitionError(AppError):
    status_code = 409
    code = "INVALID_TRANSITION"


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"code": exc.code, "message": exc.message})

    @app.exception_handler(DependencyUnavailable)
    async def handle_dependency(request: Request, exc: DependencyUnavailable) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={"code": "DEPENDENCY_UNAVAILABLE", "message": f"Service {exc.dependency} indisponible"},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0]
        field = ".".join(str(part) for part in first["loc"])
        return JSONResponse(status_code=422, content={"code": "VALIDATION_ERROR", "message": f"{field} : {first['msg']}"})
