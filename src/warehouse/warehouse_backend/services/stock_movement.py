from django.db import transaction
from django.db.models import F
from warehouse_backend.models.stock import StockMovements, StockQuantities
from warehouse_backend.serializers.stock import StockMovementItem


class InsufficientStockError(Exception):
    pass


class StockMovementService:
    @staticmethod
    @transaction.atomic
    def create_movements(
        *,
        products: list[StockMovementItem],
        reason: str,
        created_by: str,
    ) -> list[StockMovements]:
        movements: list[StockMovements] = []

        for item in sorted(products, key=lambda item: item["id"].pk):
            product = item["id"]
            amount = item["amount"]

            stock, _ = StockQuantities.objects.get_or_create(
                product=product,
            )
            movement = StockMovements.objects.create(
                product=product,
                amount=amount,
                reason=reason,
                created_by=created_by,
            )

            updated = StockQuantities.objects.filter(
                pk=stock.pk,
                amount__gte=-amount,  # checks if the stock + amount > 0
            ).update(
                amount=F("amount") + amount,
            )

            if updated == 0:
                raise InsufficientStockError(
                    f"Insufficient stock for product {product.pk}"
                )

            movements.append(movement)

        return movements
