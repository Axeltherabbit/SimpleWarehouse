from rest_framework import serializers

from warehouse_backend.models import Product


class ProductSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "price", "vat", "created_at", "created_by", "is_active"]
        read_only_fields = ["id", "created_at", "created_by", "is_active"]
