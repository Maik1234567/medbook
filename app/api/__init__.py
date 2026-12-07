"""REST API: реєстрація маршрутів і єдина обробка помилок."""
from __future__ import annotations

import logging

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from app.domain.errors import DomainError

from . import admin_routes, appointment_routes, auth_routes, catalog_routes, me_routes, report_routes  # noqa: F401
from .blueprint import api

log = logging.getLogger(__name__)


def _error(code: str, message: str, status: int, details: dict | None = None):
    return jsonify(error={"code": code, "message": message, "details": details or {}}), status


def register_api(app: Flask) -> None:
    app.register_blueprint(api)

    @app.errorhandler(DomainError)
    def handle_domain_error(exc: DomainError):
        return _error(exc.code, exc.message, exc.http_status, exc.details)

    @app.errorhandler(HTTPException)
    def handle_http_error(exc: HTTPException):
        if not request.path.startswith("/api/"):
            return exc
        codes = {404: "not_found", 405: "method_not_allowed", 400: "bad_request"}
        messages = {404: "Ресурс не знайдено", 405: "Метод не підтримується"}
        return _error(codes.get(exc.code, "http_error"), messages.get(exc.code, exc.description), exc.code)

    @app.errorhandler(Exception)
    def handle_unexpected(exc: Exception):
        log.exception("Unhandled error")
        return _error("server_error", "Внутрішня помилка сервера", 500)
