from collections.abc import Callable
from functools import wraps

from django.db import connections
from rest_framework import status
from rest_framework.test import APIClient
from warehouse_backend.serializers.product import ProductResponse


def create_product(
    authenticated_client: APIClient,
    name: str,
    price: str,
    vat: str,  # pyright: ignore[reportUndefinedVariable]
) -> ProductResponse:
    payload = {
        "name": name,
        "price": price,
        "vat": vat,
    }
    response = authenticated_client.post(
        "/api/products/",
        payload,
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED

    return response.data


"""
Safely call the db and close the connection
"""


def safe_db_call[**P, R](
    func: Callable[P, R],
) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return func(*args, **kwargs)
        finally:
            connections.close_all()

    return wrapper
