from __future__ import annotations

from dataclasses import asdict
from typing import Any

from flask import Blueprint, current_app, jsonify, render_template, request

from app.exceptions import ConflictError, NotFoundError, ValidationError

bp = Blueprint("main", __name__)


def _repo():
    return current_app.extensions["repository"]


def _config():
    return current_app.extensions["app_config"]


def _json_body() -> dict[str, Any]:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("request body must be a JSON object")
    return data


def _int_value(raw: Any, field: str) -> int:
    if raw is None or isinstance(raw, bool):
        raise ValidationError(f"missing or invalid integer '{field}'")
    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"invalid integer '{field}'") from exc


def _float_value(raw: Any, field: str) -> float:
    if raw is None or isinstance(raw, bool):
        raise ValidationError(f"missing or invalid number '{field}'")
    try:
        return float(raw)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"invalid number '{field}'") from exc


def _query_int(key: str) -> int:
    if key not in request.args:
        raise ValidationError(f"missing query parameter '{key}'")
    return _int_value(request.args.get(key), key)


# ---- error handlers ----


@bp.errorhandler(ValidationError)
def handle_validation_error(err: ValidationError):
    return jsonify(error=str(err)), 400


@bp.errorhandler(NotFoundError)
def handle_not_found(err: NotFoundError):
    return jsonify(error=str(err)), 404


@bp.errorhandler(ConflictError)
def handle_conflict(err: ConflictError):
    return jsonify(error=str(err)), 409


# ---- health & readiness ----


@bp.get("/")
def index():
    return render_template("index.html", version=_config().version)


@bp.get("/health")
def health():
    return jsonify(status="ok", version=_config().version)


@bp.get("/ready")
def ready():
    """Readiness: Check if Database is ready"""
    if _repo().healthy():
        return jsonify(status="ready")
    return jsonify(status="unavailable"), 503


# ---- users ----


@bp.post("/users")
def create_user():
    body = _json_body()
    user = _repo().add_user(body.get("username"))
    return jsonify(asdict(user)), 201


@bp.get("/users")
def get_users():
    return jsonify([asdict(u) for u in _repo().list_users()]), 200


@bp.get("/users/<int:user_id>")
def get_user(user_id: int):
    return jsonify(asdict(_repo().get_user(user_id))), 200


@bp.put("/users")
def update_user():
    body = _json_body()
    user = _repo().update_user(
        _int_value(body.get("user_id"), "user_id"), body.get("username")
    )
    return jsonify(asdict(user)), 200


@bp.delete("/users/<int:user_id>")
def delete_user(user_id: int):
    if not _repo().delete_user(user_id):
        raise NotFoundError(f"user {user_id} not found")
    return jsonify(deleted=True), 200


# ---- categories ----


@bp.post("/categories")
def create_category():
    body = _json_body()
    category = _repo().add_category(body.get("title"))
    return jsonify(asdict(category)), 201


@bp.get("/categories")
def get_categories():
    return jsonify([asdict(c) for c in _repo().list_categories()]), 200


@bp.get("/categories/<int:category_id>")
def get_category(category_id: int):
    return jsonify(asdict(_repo().get_category(category_id))), 200


@bp.put("/categories")
def update_category():
    body = _json_body()
    category = _repo().update_category(
        _int_value(body.get("category_id"), "category_id"), body.get("title")
    )
    return jsonify(asdict(category)), 200


@bp.delete("/categories/<int:category_id>")
def delete_category(category_id: int):
    if not _repo().delete_category(category_id):
        raise NotFoundError(f"category {category_id} not found")
    return jsonify(deleted=True), 200


# ---- category budgets ----


@bp.post("/budgets")
def create_category_budget():
    body = _json_body()
    item = _repo().add_category_budget(
        _int_value(body.get("user_id"), "user_id"),
        _int_value(body.get("category_id"), "category_id"),
        _float_value(body.get("budget"), "budget"),
    )
    return jsonify(asdict(item)), 201


@bp.get("/budgets")
def get_category_budgets():
    user_id = _query_int("user_id")
    if "category_id" in request.args:
        category_id = _query_int("category_id")
        item = _repo().get_category_budget(user_id, category_id)
        if item is None:
            raise NotFoundError(
                f"no budget for user {user_id} in category {category_id}"
            )
        return jsonify(asdict(item)), 200
    return jsonify([asdict(i) for i in _repo().list_category_budgets(user_id)]), 200


@bp.put("/budgets")
def update_category_budget():
    body = _json_body()
    item = _repo().update_category_budget(
        _int_value(body.get("user_id"), "user_id"),
        _int_value(body.get("category_id"), "category_id"),
        _float_value(body.get("budget"), "budget"),
    )
    return jsonify(asdict(item)), 200


@bp.delete("/budgets")
def delete_category_budget():
    user_id = _query_int("user_id")
    category_id = _query_int("category_id")
    if not _repo().delete_category_budget(user_id, category_id):
        raise NotFoundError(f"no budget for user {user_id} in category {category_id}")
    return jsonify(deleted=True), 200


# ---- purchases ----


@bp.post("/purchases")
def create_purchase():
    body = _json_body()
    purchase = _repo().add_purchase(
        _int_value(body.get("user_id"), "user_id"),
        _int_value(body.get("category_id"), "category_id"),
        _float_value(body.get("amount"), "amount"),
    )
    return jsonify(asdict(purchase)), 201


@bp.get("/purchases")
def get_purchases():
    user_id = _query_int("user_id")
    if "purchase_id" in request.args:
        purchase_id = _query_int("purchase_id")
        purchase = _repo().get_purchase(user_id, purchase_id)
        if purchase is None:
            raise NotFoundError(f"purchase {purchase_id} not found")
        return jsonify(asdict(purchase)), 200
    if "category_id" in request.args:
        category_id = _query_int("category_id")
        return jsonify(
            [asdict(p) for p in _repo().list_category(user_id, category_id)]
        ), 200
    return jsonify([asdict(p) for p in _repo().list_purchases(user_id)]), 200


@bp.put("/purchases")
def update_purchase():
    body = _json_body()
    purchase = _repo().update_purchase(
        _int_value(body.get("user_id"), "user_id"),
        _int_value(body.get("purchase_id"), "purchase_id"),
        _float_value(body.get("amount"), "amount"),
    )
    return jsonify(asdict(purchase)), 200


@bp.delete("/purchases/<int:purchase_id>")
def delete_purchase(purchase_id: int):
    if not _repo().delete_purchase(purchase_id):
        raise NotFoundError(f"purchase {purchase_id} not found")
    return jsonify(deleted=True), 200


# ---- reports ----


@bp.get("/reports/spending")
def get_spending_report():
    report = _repo().sum_categories(
        _query_int("user_id"),
        _query_int("year"),
        _query_int("month"),
    )
    return jsonify([asdict(r) for r in report]), 200
