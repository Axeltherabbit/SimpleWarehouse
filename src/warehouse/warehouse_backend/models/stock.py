from auditlog.registry import auditlog
from django.db import models

from .product import Product


class StockMovementRequests(models.Model):
    reason = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(max_length=50)

    class Meta:
        db_table = "stock_movement_requests"


class StockMovements(models.Model):
    request = models.ForeignKey(
        StockMovementRequests,
        on_delete=models.PROTECT,
        related_name="movements",
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="stock_movements", null=False
    )
    amount = models.IntegerField()

    class Meta:
        db_table = "stock_movements"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(amount=0),
                name="stock_movement_non_zero",
            )
        ]


class StockQuantities(models.Model):
    product = models.OneToOneField(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_quantity",
    )
    amount = models.IntegerField(default=0)

    class Meta:
        db_table = "stock_quantities"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gte=0),
                name="stock_quantity_non_negative",
            )
        ]


auditlog.register(StockQuantities)
