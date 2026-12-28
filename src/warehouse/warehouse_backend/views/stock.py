from rest_framework import mixins, serializers, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from warehouse_backend.models.stock import StockMovements
from warehouse_backend.serializers.stock import (
    StockMovementCreateSerializer,
    StockMovementSerializer,
)
from warehouse_backend.services.stock_movement import (
    InsufficientStockError,
    StockMovementService,
)


class StockMovementViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = StockMovements.objects.all()
    permission_classes: list[type[IsAuthenticated]] = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_serializer_class(self):
        if self.action == "create":
            return StockMovementCreateSerializer

        return StockMovementSerializer

    def create(self, request: Request) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            movements = StockMovementService.create_movements(
                products=serializer.validated_data["products"],
                reason=serializer.validated_data["reason"],
                created_by=request.user.get_username(),
            )
        except InsufficientStockError as exc:
            raise serializers.ValidationError({"products": str(exc)}) from exc

        return Response(
            StockMovementSerializer(movements, many=True).data,
            status=status.HTTP_201_CREATED,
        )
