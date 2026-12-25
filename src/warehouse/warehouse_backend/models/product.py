from django.db import models
from decimal import Decimal
from django.core.validators import MinValueValidator


class Product(models.Model):
    name = models.CharField(max_length=255, unique=True)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    vat = models.DecimalField(
        max_digits=5, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)
