from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from rest_framework import status
from warehouse_backend.models.stock import (
    StockMovementRequests,
    StockMovements,
    StockQuantities,
)
from warehouse_backend.serializers.product import ProductResponse
from warehouse_backend.serializers.stock import StockMovementRequestResponse
from warehouse_backend.tests.integration.test_helpers import (
    create_product,
    create_stock_movement,
    safe_db_call,
)


class ProductTestBase:
    url = "/api/stocks/"
    product_one: ProductResponse
    product_two: ProductResponse

    @pytest.fixture(autouse=True)
    def setup(self, authenticated_client):
        self.product_one = create_product(
            authenticated_client,
            name="Test Product 1",
            price="10.00",
            vat="22.00",
        )

        self.product_two = create_product(
            authenticated_client,
            name="Test Product 2",
            price="10.00",
            vat="22.00",
        )


@pytest.mark.django_db
class TestStock:
    class TestGetStockMovements(ProductTestBase):
        def test_should_get_stock_movements(self, authenticated_client):
            for _ in range(10):
                create_stock_movement(
                    authenticated_client,
                    movements=[
                        {"id": self.product_one["id"], "amount": 5},
                        {"id": self.product_two["id"], "amount": 3},
                    ],
                    reason="Test movement",
                )

            response = authenticated_client.get(
                self.url,
                format="json",
            )

            assert response.status_code == status.HTTP_200_OK, response.data

            assert response.data["count"] == 10
            assert response.data["next"] == None
            assert response.data["previous"] == None
            assert len(response.data["results"]) == 10

            first_request = response.data["results"][0]
            assert first_request["reason"] == "Test movement"
            assert first_request["created_at"] is not None
            assert first_request["created_by"] == "testuser"

            first_request_movements = first_request["movements"]
            assert len(first_request_movements) == 2

        def test_should_get_stock_movements_second_page(self, authenticated_client):
            for _ in range(100):
                create_stock_movement(
                    authenticated_client,
                    movements=[
                        {"id": self.product_one["id"], "amount": 5},
                        {"id": self.product_two["id"], "amount": 3},
                    ],
                    reason="Test movement",
                )

            response = authenticated_client.get(
                self.url,
                {"page": 2},
                format="json",
            )

            assert response.status_code == status.HTTP_200_OK, response.data

            assert response.data["count"] == 100
            assert response.data["next"].endswith("/api/stocks/?page=3")
            assert response.data["previous"].endswith("/api/stocks/")
            assert len(response.data["results"]) == 20

        def test_should_get_an_empty_response(self, authenticated_client):
            response = authenticated_client.get(
                self.url,
                format="json",
            )

            assert response.status_code == status.HTTP_200_OK, response.data

            assert response.data["count"] == 0
            assert response.data["next"] == None
            assert response.data["previous"] == None
            assert len(response.data["results"]) == 0

        def test_should_get_a_movement(self, authenticated_client):
            movement = create_stock_movement(
                authenticated_client,
                movements=[
                    {"id": self.product_one["id"], "amount": 5},
                    {"id": self.product_two["id"], "amount": 3},
                ],
                reason="Test movement",
            )

            response = authenticated_client.get(
                f"{self.url}{movement["id"]}/",
                format="json",
            )

            assert response.status_code == status.HTTP_200_OK
            movement_response: StockMovementRequestResponse = response.data

            assert movement_response["id"] is not None
            assert movement_response["reason"] == "Test movement"
            assert movement_response["created_at"] is not None
            assert movement_response["created_by"] == "testuser"
            assert len(movement_response["movements"]) == 2

    class TestPostStockMovements(ProductTestBase):
        def test_should_create_a_positive_stock_movement(self, authenticated_client):
            payload: dict[str, Any] = {
                "products": [
                    {
                        "id": self.product_one["id"],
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
            movement_response: StockMovementRequestResponse = response.data

            assert movement_response["id"] is not None
            assert movement_response["reason"] == "Received delivery"
            assert movement_response["created_at"] is not None
            assert movement_response["created_by"] == "testuser"
            assert len(movement_response["movements"]) == 1

            assert StockMovementRequests.objects.count() == 1
            assert StockMovements.objects.count() == 1
            assert StockQuantities.objects.count() == 1

            movement_request = StockMovementRequests.objects.get()
            movement = StockMovements.objects.get()
            quantity = StockQuantities.objects.get()

            assert movement.product.pk == self.product_one["id"]
            assert movement.amount == 10
            assert movement_request.reason == "Received delivery"
            assert (
                movement_request.created_by == response.wsgi_request.user.get_username()
            )
            assert movement_request.created_at is not None

            assert quantity.product.pk == self.product_one["id"]
            assert quantity.amount == 10

        def test_should_create_a_negative_stock_movement(self, authenticated_client):
            payloadDelivery: dict[str, Any] = {
                "products": [
                    {
                        "id": self.product_one["id"],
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
                        "id": self.product_one["id"],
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
            assert StockMovementRequests.objects.count() == 2
            assert StockMovements.objects.count() == 2
            assert StockQuantities.objects.count() == 1

            movement_request = StockMovementRequests.objects.get(reason="Sold")
            movement = StockMovements.objects.get(amount=-1)
            quantity = StockQuantities.objects.get()

            assert movement.product.pk == self.product_one["id"]
            assert movement.amount == -1
            assert movement_request.reason == "Sold"
            assert (
                movement_request.created_by == response.wsgi_request.user.get_username()
            )
            assert movement_request.created_at is not None

            assert quantity.product.pk == self.product_one["id"]
            assert quantity.amount == 9

        def test_should_not_allow_stock_quantity_to_go_below_zero(
            self, authenticated_client
        ):
            payloadDelivery: dict[str, Any] = {
                "products": [
                    {
                        "id": self.product_one["id"],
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
                        "id": self.product_one["id"],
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
            assert StockMovementRequests.objects.count() == 1
            assert StockMovements.objects.count() == 1
            assert StockQuantities.objects.count() == 1

            movement_request = StockMovementRequests.objects.get()
            movement = StockMovements.objects.get()
            quantity = StockQuantities.objects.get()

            assert movement.product.pk == self.product_one["id"]
            assert movement.amount == 10
            assert movement_request.reason == "Received delivery"
            assert (
                movement_request.created_by == response.wsgi_request.user.get_username()
            )
            assert movement_request.created_at is not None

            assert quantity.product.pk == self.product_one["id"]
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
            payload = {
                "products": [
                    {
                        "id": self.product_one["id"],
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
                        "id": self.product_one["id"],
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

            assert (
                StockMovementRequests.objects.count() == 4
            )  # initial delivery + 3 withdraws
            assert StockMovements.objects.count() == 4  # initial delivery + 3 withdraws
            assert StockQuantities.objects.count() == 1

            quantity = StockQuantities.objects.get()

            assert quantity.product.pk == self.product_one["id"]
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
            payload = {
                "products": [
                    {
                        "id": self.product_one["id"],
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
            assert StockMovementRequests.objects.count() == 0
