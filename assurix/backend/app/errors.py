import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class AppError(Exception):
    def __init__(self, status, code, message, **fields):
        super().__init__(message)
        self.status = status
        self.payload = {"error": code, "message": message, **fields}


def register(app):
    @app.exception_handler(AppError)
    async def application_error(request, exc):
        return JSONResponse(exc.payload, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def validation(request, exc):
        fields = [{"field": list(e["loc"]), "message": e["msg"]} for e in exc.errors()]
        return JSONResponse({"error": "validation_error", "message": "Invalid request",
                             "detail": {"fields": fields}}, status_code=422)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        code = "not_found" if exc.status_code == 404 else "validation_error"
        return JSONResponse({"error": code, "message": str(exc.detail)},
                            status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        logging.exception("Unexpected application error")
        return JSONResponse({"error": "internal_error", "message": "Internal server error"},
                            status_code=500)