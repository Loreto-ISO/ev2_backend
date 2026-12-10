from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
)
from django.db import models

from .validators import (
    PRECIO_MINIMO,
    PRECIO_MAXIMO,
    STOCK_MINIMO,
    STOCK_MAXIMO,
)


# ============================================================
# MODELO CATEGORIA
# ============================================================

class Categoria(models.Model):

    nombre = models.CharField(
        max_length=30,
        unique=True,
    )

    slug = models.SlugField(
        max_length=70,
        unique=True,
    )

    activa = models.BooleanField(
        default=True,
    )

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"

    def __str__(self):
        return self.nombre


# ============================================================
# MODELO PRODUCTO
# ============================================================

class Producto(models.Model):

    nombre = models.CharField(
        max_length=120,
    )

    descripcion = models.TextField(
        max_length=200,
    )

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="productos",
    )

    precio = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[
            MinValueValidator(PRECIO_MINIMO),
            MaxValueValidator(PRECIO_MAXIMO),
        ],
    )

    stock = models.PositiveIntegerField(
        default=0,
        validators=[
            MinValueValidator(STOCK_MINIMO),
            MaxValueValidator(STOCK_MAXIMO),
        ],
    )

    imagen = models.ImageField(
        upload_to="productos/",
        blank=True,
        null=True,
    )

    activo = models.BooleanField(
        default=True,
    )

    creado_en = models.DateTimeField(
        auto_now_add=True,
    )

    actualizado_en = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Producto"
        verbose_name_plural = "Productos"

    def __str__(self):
        return self.nombre