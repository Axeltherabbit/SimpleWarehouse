import pytest
from rest_framework import status
from rest_framework.test import APIClient


class TestMethodNotAllowed:
    unauthenticatedClient = APIClient()

    @pytest.mark.parametrize(
        "testCase",
        [
            {"url": "/api/products/1/", "methods": ["delete", "put", "post"]},
            {"url": "/api/products/", "methods": ["delete", "put", "patch"]},
            {"url": "/api/stocks/", "methods": ["delete", "put", "patch"]},
        ],
    )
    def test_method_not_allowed(self, authenticated_client, testCase):
        for method in testCase["methods"]:
            methodCall = getattr(authenticated_client, method)

            response = methodCall(testCase["url"], format="json")

            assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    @pytest.mark.parametrize(
        "url",
        ["/api/products/1/", "/api/products/", "/api/stocks/"],
    )
    def test_unauthenticated_client_returns_forbidden(self, authenticated_client, url):
        for method in ["delete", "put", "patch", "post", "get"]:
            methodCall = getattr(self.unauthenticatedClient, method)

            response = methodCall(url, format="json")

            assert response.status_code == status.HTTP_403_FORBIDDEN
