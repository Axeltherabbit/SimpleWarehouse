from decimal import ROUND_HALF_UP, Decimal
from typing import TypedDict

from rest_framework import serializers
from warehouse_backend.models.product import Product

from .mixins import StrictFieldsMixin


class ProductSerializer(StrictFieldsMixin, serializers.HyperlinkedModelSerializer):
    gross_price = serializers.SerializerMethodField()
    quantity = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "price",
            "vat",
            "created_at",
            "created_by",
            "is_active",
            "quantity",
            "gross_price",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "created_by",
            "is_active",
            "quantity",
            "gross_price",
        ]

    def get_gross_price(self, obj):
        gross_price = obj.price * (1 + obj.vat / Decimal("100"))
        return str(gross_price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    def get_quantity(self, obj: Product) -> int:
        if hasattr(obj, "stock_quantity"):
            return obj.stock_quantity.amount

        return 0


class ProductResponse(TypedDict):
    id: int
    name: str
    price: str
    vat: str
    created_at: str
    created_by: str
    is_active: bool
    gross_price: str
    quantity: int


class ProductUpdateSerializer(
    StrictFieldsMixin, serializers.HyperlinkedModelSerializer
):
    class Meta:
        model = Product
        fields = ["is_active", "price", "vat"]
