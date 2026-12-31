import pytest
from rest_framework import status


class TestNotFound:
    @pytest.mark.parametrize(
        "testCase",
        [
            {"url": "/api/products/999/", "methods": ["get", "patch"]},
            {"url": "/api/stocks/999/", "methods": ["get"]},
        ],
    )
    def test_notFound(self, authenticated_client, testCase):
        for method in testCase["methods"]:
            methodCall = getattr(authenticated_client, method)

            response = methodCall(testCase["url"], format="json")

            assert response.status_code == status.HTTP_404_NOT_FOUND
