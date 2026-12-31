from typing import TypedDict

from rest_framework import serializers
from warehouse_backend.models.product import Product
from warehouse_backend.models.stock import (
    StockMovementRequests,
    StockMovements,
)
from warehouse_backend.serializers.product import ProductResponse


class StockMovementProductSerializer(serializers.Serializer):
    id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.filter(is_active=True),
    )
    amount = serializers.IntegerField()

    def validate_amount(self, value: int) -> int:
        if value == 0:
            raise serializers.ValidationError("Amount cannot be zero.")

        return value


class StockMovementItem(TypedDict):
    id: Product
    amount: int


class StockMovementCreateSerializer(serializers.Serializer):
    products = StockMovementProductSerializer(
        many=True,
        allow_empty=False,
    )
    reason = serializers.CharField(max_length=50)

    def validate_products(
        self,
        products: list[StockMovementItem],
    ) -> list[StockMovementItem]:
        product_ids = [item["id"].pk for item in products]

        if len(product_ids) != len(set(product_ids)):
            raise serializers.ValidationError("Duplicate products are not allowed.")

        return products


class StockMovementSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockMovements
        fields = [
            "id",
            "product",
            "amount",
        ]
        read_only_fields = fields


class StockMovementResponse(TypedDict):
    id: int
    product: ProductResponse
    amount: int


class StockMovementRequestSerializer(serializers.ModelSerializer):
    movements = StockMovementSerializer(many=True, read_only=True)

    class Meta:
        model = StockMovementRequests
        fields = [
            "id",
            "reason",
            "created_at",
            "created_by",
            "movements",
        ]
        read_only_fields = fields


class StockMovementRequestResponse(TypedDict):
    id: int
    reason: str
    created_at: str
    created_by: str
    movements: list[StockMovementResponse]
