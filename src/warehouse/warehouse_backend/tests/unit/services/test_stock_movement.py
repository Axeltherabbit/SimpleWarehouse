from unittest.mock import ANY, MagicMock, call, patch

import pytest
from django.db.models import F
from warehouse_backend.models.product import Product
from warehouse_backend.serializers.stock import StockMovementRequestResponse
from warehouse_backend.services.stock_movement import (
    InsufficientStockError,
    InvalidRequestNoProducts,
    StockMovementService,
)


@pytest.fixture
def product():
    return Product(pk=1, name="Test Product")


@pytest.fixture
def stock_quantities():
    with patch("warehouse_backend.services.stock_movement.StockQuantities") as mock:
        stock = MagicMock(pk=1)

        mock.objects.get_or_create.return_value = (stock, False)
        mock.objects.filter.return_value.update.return_value = 1

        yield mock


@pytest.fixture
def stock_movements():
    with patch("warehouse_backend.services.stock_movement.StockMovements") as mock:
        yield mock


@pytest.fixture
def stock_movement_requests():
    with patch(
        "warehouse_backend.services.stock_movement.StockMovementRequests"
    ) as mock:
        yield mock


@pytest.fixture
def create_movements():
    return StockMovementService.create_movements.__wrapped__


class TestStockMovementService:

    @pytest.mark.parametrize(
        "amount, reason",
        [
            (10, "delivery"),
            (1, "delivery"),
            (-5, "wastage"),
            (-1, "invoice"),
            (1000, "delivery"),
        ],
    )
    def test_create_movement_successfully(
        self,
        product,
        stock_quantities,
        stock_movements,
        stock_movement_requests,
        create_movements,
        amount,
        reason,
    ):
        products = [{"id": product, "amount": amount}]

        result: StockMovementRequestResponse = create_movements(
            products=products,
            reason=reason,
            created_by="test_user",
        )

        stock_movement_requests.objects.create.assert_called_once_with(
            reason=reason,
            created_by="test_user",
        )

        stock_quantities.objects.get_or_create.assert_called_once_with(
            product=product,
        )

        stock_movements.objects.create.assert_called_once_with(
            product=product, amount=amount, request=ANY
        )

        stock_quantities.objects.filter.assert_called_once_with(
            pk=1,
            amount__gte=-amount,
        )

        stock_quantities.objects.filter.return_value.update.assert_called_once_with(
            amount=F("amount") + amount,
        )

        assert result is stock_movement_requests.objects.create.return_value

    def test_create_movement_with_insufficient_stock_raises_error(
        self,
        product,
        stock_quantities,
        stock_movements,
        create_movements,
        stock_movement_requests,
    ):
        stock_quantities.objects.filter.return_value.update.return_value = 0

        products = [{"id": product, "amount": -10}]

        with pytest.raises(
            InsufficientStockError,
            match="Insufficient stock for product 1",
        ):
            create_movements(
                products=products,
                reason="wastage",
                created_by="test_user",
            )

        stock_quantities.objects.filter.assert_called_once_with(
            pk=1,
            amount__gte=10,
        )

        stock_movement_requests.objects.create.assert_called_once_with(
            reason="wastage",
            created_by="test_user",
        )

        stock_movements.objects.create.assert_called_once()

    def test_multiple_products_are_processed_in_ascending_pk_order(
        self,
        stock_quantities,
        stock_movements,
        create_movements,
        stock_movement_requests,
    ):
        product_1 = Product(pk=1)
        product_2 = Product(pk=2)
        product_3 = Product(pk=3)

        products = [
            {"id": product_3, "amount": 30},
            {"id": product_1, "amount": 10},
            {"id": product_2, "amount": 20},
        ]

        movements = [MagicMock(), MagicMock(), MagicMock()]

        stock_movements.objects.create.side_effect = movements

        stock_quantities.objects.get_or_create.side_effect = [
            (MagicMock(pk=1), False),
            (MagicMock(pk=2), False),
            (MagicMock(pk=3), False),
        ]

        result = create_movements(
            products=products,
            reason="delivery",
            created_by="test_user",
        )

        stock_movement_requests.objects.create.assert_called_once_with(
            reason="delivery",
            created_by="test_user",
        )

        assert stock_quantities.objects.get_or_create.call_args_list == [
            call(product=product_1),
            call(product=product_2),
            call(product=product_3),
        ]

        assert stock_movements.objects.create.call_args_list == [
            call(
                product=product_1,
                amount=10,
                request=ANY,
            ),
            call(
                product=product_2,
                amount=20,
                request=ANY,
            ),
            call(
                product=product_3,
                amount=30,
                request=ANY,
            ),
        ]

        assert result is stock_movement_requests.objects.create.return_value

    def test_empty_product_list_throws_an_invalid_request_error(
        self,
        stock_quantities,
        stock_movements,
        stock_movement_requests,
        create_movements,
    ):
        try:
            create_movements(
                products=[],
                reason="delivery",
                created_by="test_user",
            )
        except InvalidRequestNoProducts:
            pass

        stock_movement_requests.objects.create.assert_not_called()
        stock_quantities.objects.get_or_create.assert_not_called()
        stock_quantities.objects.filter.assert_not_called()
        stock_movements.objects.create.assert_not_called()

    def test_processing_stops_when_a_product_has_insufficient_stock(
        self,
        stock_quantities,
        stock_movements,
        stock_movement_requests,
        create_movements,
    ):
        products = [
            {"id": Product(pk=1), "amount": -5},
            {"id": Product(pk=2), "amount": -10},
            {"id": Product(pk=3), "amount": -15},
        ]

        stock_quantities.objects.filter.return_value.update.side_effect = [
            1,
            0,
        ]

        with pytest.raises(
            InsufficientStockError,
            match="Insufficient stock for product 2",
        ):
            create_movements(
                products=products,
                reason="invoice",
                created_by="test_user",
            )

        assert stock_movements.objects.create.call_count == 2
        assert stock_quantities.objects.get_or_create.call_count == 2
        assert stock_quantities.objects.filter.call_count == 2

    def test_create_movement_for_product_without_existing_stock(
        self,
        product,
        stock_quantities,
        stock_movements,
        stock_movement_requests,
        create_movements,
    ):
        stock = MagicMock(pk=42)

        stock_quantities.objects.get_or_create.return_value = (
            stock,
            True,
        )

        result = create_movements(
            products=[{"id": product, "amount": 10}],
            reason="delivery",
            created_by="test_user",
        )

        stock_quantities.objects.filter.assert_called_once_with(
            pk=42,
            amount__gte=-10,
        )

        stock_movement_requests.objects.create.assert_called_once_with(
            reason="delivery",
            created_by="test_user",
        )

        assert result is stock_movement_requests.objects.create.return_value
