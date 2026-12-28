from typing import TypedDict

from rest_framework import serializers
from warehouse_backend.models.product import Product

from .mixins import StrictFieldsMixin


class ProductSerializer(StrictFieldsMixin, serializers.HyperlinkedModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "price", "vat", "created_at", "created_by", "is_active"]
        read_only_fields = ["id", "created_at", "created_by", "is_active"]


class ProductResponse(TypedDict):
    id: int
    name: str
    price: str
    vat: str
    created_at: str
    created_by: str
    is_active: bool


class ProductUpdateSerializer(
    StrictFieldsMixin, serializers.HyperlinkedModelSerializer
):
    class Meta:
        model = Product
        fields = ["is_active", "price", "vat"]
