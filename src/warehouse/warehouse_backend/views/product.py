from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from warehouse_backend.models import Product
from warehouse_backend.serializers import ProductSerializer


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user.username)
