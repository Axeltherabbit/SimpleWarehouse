from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from warehouse_backend.models.product import Product
from warehouse_backend.serializers.product import (
    ProductSerializer,
    ProductUpdateSerializer,
)


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_serializer_class(self):
        if self.action == "partial_update":
            return ProductUpdateSerializer

        return super().get_serializer_class()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.username)
