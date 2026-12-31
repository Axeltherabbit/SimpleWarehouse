from decimal import Decimal
from typing import Any

import pytest
from rest_framework import status
from warehouse_backend.models.product import Product
from warehouse_backend.serializers.product import ProductResponse
from warehouse_backend.tests.integration.test_helpers import create_product


class ProductTestBase:
    url = "/api/products/"
    urlstock = "/api/stocks/"


@pytest.mark.django_db
class TestProducts:
    class TestGet(ProductTestBase):
        def test_get_products(self, authenticated_client):
            Product.objects.create(
                name="Test Product",
                price=Decimal("10.00"),
                vat=Decimal("22.00"),
                created_by="testuser",
            )

            Product.objects.create(
                name="Test Product 2",
                price=Decimal("10.00"),
                vat=Decimal("22.00"),
                created_by="testuser",
            )

            response = authenticated_client.get(self.url)

            assert response.status_code == status.HTTP_200_OK

            data = response.data

            if isinstance(data, dict):
                data = data["results"]

            assert len(data) == 2
            assert data[0]["name"] == "Test Product"
            assert data[1]["name"] == "Test Product 2"

        def test_get_a_product(self, authenticated_client):
            product = Product.objects.create(
                name="Test Product",
                price=Decimal("10.00"),
                vat=Decimal("22.00"),
                created_by="testuser",
            )

            response = authenticated_client.get(f"{self.url}{product.pk}/")

            assert response.status_code == status.HTTP_200_OK

            data = response.data
            assert data["id"] == product.pk
            assert data["name"] == product.name
            assert data["vat"] == "22.00"
            assert data["price"] == "10.00"
            assert data["gross_price"] == "12.20"
            assert data["net_stock_value"] == "0.00"
            assert data["quantity"] == 0

        def test_should_get_correct_product_quantity_after_stock_movement(
            self, authenticated_client
        ):
            product: ProductResponse = create_product(
                authenticated_client,
                name="Test Product",
                price="10.00",
                vat="22.00",
            )

            payload: dict[str, Any] = {
                "products": [
                    {
                        "id": product["id"],
                        "amount": 10,
                    }
                ],
                "reason": "Received delivery",
            }

            responseMovement = authenticated_client.post(
                self.urlstock,
                payload,
                format="json",
            )

            assert responseMovement.status_code == status.HTTP_201_CREATED

            responseProduct = authenticated_client.get(f"{self.url}{product["id"]}/")

            assert responseProduct.status_code == status.HTTP_200_OK

            data = responseProduct.data
            assert data["quantity"] == 10
            assert data["net_stock_value"] == "100.00"

    class TestPost(ProductTestBase):
        def test_create_product(self, authenticated_client):
            payload = {
                "name": "Test Product",
                "price": "10.00",
                "vat": "22.00",
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_201_CREATED, response.data
            assert Product.objects.count() == 1

            product = Product.objects.get(name="Test Product")

            assert product.price == Decimal("10.00")
            assert product.vat == Decimal("22.00")
            assert product.is_active is True

        @pytest.mark.parametrize(
            "price",
            [
                "-10.00",
                "10.999",
                "invalid",
                "99999999999.00",
                "",
                None,
                "inf",
                "NaN",
                "-inf",
            ],
        )
        def test_create_product_with_invalid_price_returns_bad_request(
            self, authenticated_client, price
        ):
            payload = {
                "name": "Test Product",
                "price": price,
                "vat": "22.00",
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "price" in response.data
            assert Product.objects.count() == 0

        @pytest.mark.parametrize(
            "vat",
            [
                "-10.00",
                "10.999",
                "invalid",
                "99999999999.00",
                "",
                None,
                "inf",
                "NaN",
                "-inf",
            ],
        )
        def test_create_product_with_invalid_vat_returns_bad_request(
            self, authenticated_client, vat
        ):
            payload = {
                "name": "Test Product",
                "price": "1.0",
                "vat": vat,
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "vat" in response.data
            assert Product.objects.count() == 0

        def test_create_product_with_description_too_long(self, authenticated_client):
            payload = {
                "name": "X" * 256,
                "price": "1.0",
                "vat": "10.0",
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "name" in response.data
            assert Product.objects.count() == 0

        def test_create_product_without_name_returns_bad_request(
            self, authenticated_client
        ):
            payload = {
                "price": "10.00",
                "vat": "22.00",
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "name" in response.data
            assert Product.objects.count() == 0

        def test_create_product_with_additional_fields_returns_bad_request(
            self, authenticated_client
        ):
            payload = {
                "name": "TEST",
                "price": "10.00",
                "vat": "22.00",
                "is_active": False,
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "is_active" in response.data
            assert Product.objects.count() == 0

        def test_create_duplicate_product(self, authenticated_client):
            payload = {
                "name": "Test Product",
                "price": "10.00",
                "vat": "22.00",
            }

            first = authenticated_client.post(self.url, payload, format="json")

            second = authenticated_client.post(self.url, payload, format="json")

            assert first.status_code == status.HTTP_201_CREATED
            assert second.status_code == status.HTTP_400_BAD_REQUEST
            assert Product.objects.count() == 1

    class TestPatch(ProductTestBase):
        def test_patch_not_allowed_fields_returns_bad_request(
            self, authenticated_client
        ):
            payload = {
                "name": "Test Product",
                "price": "10.00",
                "vat": "22.00",
            }

            authenticated_client.post(self.url, payload, format="json")

            product = Product.objects.get(name=payload["name"])

            update_payload = {
                "name": "trying name update",
            }

            response = authenticated_client.patch(
                f"{self.url}{product.pk}/", update_payload, format="json"
            )

            print(response.data)

            assert response.status_code == status.HTTP_400_BAD_REQUEST

        def test_deactivate_and_activate_product(self, authenticated_client):
            payload = {
                "name": "Test Product",
                "price": "10.00",
                "vat": "22.00",
            }

            authenticated_client.post(self.url, payload, format="json")

            product = Product.objects.get(name=payload["name"])

            assert product.is_active == True

            deactivate_payload = {
                "is_active": False,
            }

            response_deactivate = authenticated_client.patch(
                f"{self.url}{product.pk}/", deactivate_payload, format="json"
            )

            assert response_deactivate.status_code == status.HTTP_200_OK

            product = Product.objects.get(name=payload["name"])

            assert product.is_active == False

            activate_payload = {
                "is_active": True,
            }

            response_reactivate = authenticated_client.patch(
                f"{self.url}{product.pk}/", activate_payload, format="json"
            )

            product = Product.objects.get(name=payload["name"])

            assert response_reactivate.status_code == status.HTTP_200_OK
            assert product.is_active == True

        def test_update_product_vat(self, authenticated_client):
            payload = {
                "name": "Test Product",
                "price": "10.00",
                "vat": "22.00",
            }

            authenticated_client.post(self.url, payload, format="json")

            product = Product.objects.get(name=payload["name"])

            assert product.vat == Decimal("22.00")

            patch_payload = {
                "vat": "11.00",
            }

            response_update = authenticated_client.patch(
                f"{self.url}{product.pk}/", patch_payload, format="json"
            )

            assert response_update.status_code == status.HTTP_200_OK

            product = Product.objects.get(name=payload["name"])

            assert product.vat == Decimal("11.00")

        def test_update_product_price(self, authenticated_client):
            payload = {
                "name": "Test Product",
                "price": "10.00",
                "vat": "22.00",
            }

            authenticated_client.post(self.url, payload, format="json")

            product = Product.objects.get(name=payload["name"])

            assert product.price == Decimal("10.00")

            patch_payload = {
                "price": "15.00",
            }

            response_update = authenticated_client.patch(
                f"{self.url}{product.pk}/", patch_payload, format="json"
            )

            assert response_update.status_code == status.HTTP_200_OK

            product = Product.objects.get(name=payload["name"])

            assert product.price == Decimal("15.00")

        def test_patch_multiple_fields(self, authenticated_client):
            payload = {
                "name": "Test Product",
                "price": "10.00",
                "vat": "22.00",
            }

            authenticated_client.post(self.url, payload, format="json")

            product = Product.objects.get(name=payload["name"])

            assert product.price == Decimal("10.00")
            assert product.vat == Decimal("22.00")
            assert product.is_active == True

            patch_payload = {"price": "15.00", "vat": "20.00", "is_active": False}

            response_update = authenticated_client.patch(
                f"{self.url}{product.pk}/", patch_payload, format="json"
            )

            assert response_update.status_code == status.HTTP_200_OK

            product = Product.objects.get(name=payload["name"])

            assert product.price == Decimal("15.00")
            assert product.vat == Decimal("20.00")
            assert product.is_active == False
