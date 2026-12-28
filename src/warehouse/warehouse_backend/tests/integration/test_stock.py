from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from rest_framework import status
from warehouse_backend.models.stock import StockMovements, StockQuantities
from warehouse_backend.serializers.product import ProductResponse
from warehouse_backend.tests.integration.test_helpers import (
    create_product,
    safe_db_call,
)


class ProductTestBase:
    url = "/api/stocks/"


@pytest.mark.django_db
class TestStock:
    class TestStockMovements(ProductTestBase):
        def test_should_create_a_positive_stock_movement(self, authenticated_client):
            product_one: ProductResponse = create_product(
                authenticated_client,
                name="Test Product",
                price="10.00",
                vat="22.00",
            )

            payload: dict[str, Any] = {
                "products": [
                    {
                        "id": product_one["id"],
                        "amount": 10,
                    }
                ],
                "reason": "Received delivery",
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_201_CREATED
            assert StockMovements.objects.count() == 1
            assert StockQuantities.objects.count() == 1

            movement = StockMovements.objects.get()
            quantity = StockQuantities.objects.get()

            assert movement.product.pk == product_one["id"]
            assert movement.amount == 10
            assert movement.reason == "Received delivery"
            assert movement.created_by == response.wsgi_request.user.get_username()
            assert movement.created_at is not None

            assert quantity.product.pk == product_one["id"]
            assert quantity.amount == 10

        def test_should_create_a_negative_stock_movement(self, authenticated_client):
            # filling warehouse
            product_one: ProductResponse = create_product(
                authenticated_client,
                name="Test Product",
                price="10.00",
                vat="22.00",
            )

            payloadDelivery: dict[str, Any] = {
                "products": [
                    {
                        "id": product_one["id"],
                        "amount": 10,
                    }
                ],
                "reason": "Received delivery",
            }

            response = authenticated_client.post(
                self.url,
                payloadDelivery,
                format="json",
            )

            assert response.status_code == status.HTTP_201_CREATED

            # removing stock
            payloadSale: dict[str, Any] = {
                "products": [
                    {
                        "id": product_one["id"],
                        "amount": -1,
                    }
                ],
                "reason": "Sold",
            }

            response = authenticated_client.post(
                self.url,
                payloadSale,
                format="json",
            )

            assert response.status_code == status.HTTP_201_CREATED

            # should rollback the transaction and not alter the stock
            assert StockMovements.objects.count() == 2
            assert StockQuantities.objects.count() == 1

            movement = StockMovements.objects.get(reason="Sold")
            quantity = StockQuantities.objects.get()

            assert movement.product.pk == product_one["id"]
            assert movement.amount == -1
            assert movement.reason == "Sold"
            assert movement.created_by == response.wsgi_request.user.get_username()
            assert movement.created_at is not None

            assert quantity.product.pk == product_one["id"]
            assert quantity.amount == 9

        def test_should_not_allow_stock_quantity_to_go_below_zero(
            self, authenticated_client
        ):
            # filling warehouse
            product_one: ProductResponse = create_product(
                authenticated_client,
                name="Test Product",
                price="10.00",
                vat="22.00",
            )

            payloadDelivery: dict[str, Any] = {
                "products": [
                    {
                        "id": product_one["id"],
                        "amount": 10,
                    }
                ],
                "reason": "Received delivery",
            }

            response = authenticated_client.post(
                self.url,
                payloadDelivery,
                format="json",
            )

            assert response.status_code == status.HTTP_201_CREATED

            # removing stock
            payloadSale: dict[str, Any] = {
                "products": [
                    {
                        "id": product_one["id"],
                        "amount": -11,  # the warehouse has only 10 items for this product
                    }
                ],
                "reason": "Sold",
            }

            response = authenticated_client.post(
                self.url,
                payloadSale,
                format="json",
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST

            # should rollback the transaction and not alter the stock
            assert StockMovements.objects.count() == 1
            assert StockQuantities.objects.count() == 1

            movement = StockMovements.objects.get()
            quantity = StockQuantities.objects.get()

            assert movement.product.pk == product_one["id"]
            assert movement.amount == 10
            assert movement.reason == "Received delivery"
            assert movement.created_by == response.wsgi_request.user.get_username()
            assert movement.created_at is not None

            assert quantity.product.pk == product_one["id"]
            assert quantity.amount == 10

        def test_should_return_not_bad_request_if_a_product_does_not_exist(
            self, authenticated_client
        ):
            payloadDelivery: dict[str, Any] = {
                "products": [
                    {
                        "id": 12323,
                        "amount": 10,
                    }
                ],
                "reason": "Received delivery",
            }

            response = authenticated_client.post(
                self.url,
                payloadDelivery,
                format="json",
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST

            assert 'Invalid pk "12323" - object does not exist' in str(response.data)

        @pytest.mark.django_db(transaction=True)
        def test_concurrent_stock_movements_should_preserve_stock_integrity(
            self,
            authenticated_client,
        ):
            product: ProductResponse = create_product(
                authenticated_client,
                name="Test Product",
                price="10.00",
                vat="22.00",
            )

            payload = {
                "products": [
                    {
                        "id": product["id"],
                        "amount": 100,
                    }
                ],
                "reason": "Initial delivery",
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_201_CREATED

            withdrawal_payload = {
                "products": [
                    {
                        "id": product["id"],
                        "amount": -30,
                    }
                ],
                "reason": "Concurrent withdrawal",
            }

            with ThreadPoolExecutor(max_workers=10) as executor:
                responses = list(
                    executor.map(
                        safe_db_call(
                            lambda _: authenticated_client.post(
                                self.url,
                                withdrawal_payload,
                                format="json",
                            )
                        ),
                        range(3),
                    )
                )

            status_codes = [response.status_code for response in responses]

            assert status_codes.count(status.HTTP_201_CREATED) == 3

            assert StockMovements.objects.count() == 4  # initial delivery + 3 withdraws
            assert StockQuantities.objects.count() == 1

            quantity = StockQuantities.objects.get()

            assert quantity.product.pk == product["id"]
            assert quantity.amount == 10

            assert StockMovements.objects.filter(amount=-30).count() == 3

        @pytest.mark.parametrize(
            "invalid_fields",
            [
                pytest.param({"products": []}, id="empty-products"),
                pytest.param({"products": None}, id="null-products"),
                pytest.param({"products": {}}, id="products-not-a-list"),
                pytest.param({"products": "invalid"}, id="products-as-string"),
                pytest.param({"reason": ""}, id="empty-reason"),
                pytest.param({"reason": "   "}, id="whitespace-reason"),
                pytest.param({"reason": None}, id="null-reason"),
                pytest.param({"reason": "a" * 51}, id="reason-too-long"),
            ],
        )
        def test_should_reject_invalid_stock_movement_payload(
            self,
            authenticated_client,
            invalid_fields,
        ):
            product: ProductResponse = create_product(
                authenticated_client,
                name="Test Product",
                price="10.00",
                vat="22.00",
            )

            payload = {
                "products": [
                    {
                        "id": product["id"],
                        "amount": 10,
                    }
                ],
                "reason": "Received delivery",
                **invalid_fields,
            }

            response = authenticated_client.post(
                self.url,
                payload,
                format="json",
            )

            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert next(iter(invalid_fields)) in response.data

            assert StockMovements.objects.count() == 0
            assert StockQuantities.objects.count() == 0
