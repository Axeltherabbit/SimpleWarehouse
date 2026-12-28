from typing import Any, TypedDict

from rest_framework import serializers
from warehouse_backend.models.product import Product
from warehouse_backend.models.stock import StockMovements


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
        products: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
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
            "reason",
            "created_at",
            "created_by",
        ]
        read_only_fields = fields
