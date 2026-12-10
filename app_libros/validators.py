from decimal import Decimal

from django.core.exceptions import ValidationError


# ============================================================
# LIMITES DE PRECIO
# ============================================================

PRECIO_MINIMO = Decimal("1.00")
PRECIO_MAXIMO = Decimal("999990.00")


# ============================================================
# LIMITES DE STOCK
# ============================================================

STOCK_MINIMO = 0
STOCK_MAXIMO = 999


# ============================================================
# VALIDACION DE IMAGENES
# ============================================================

TAMANO_MAXIMO_IMAGEN = 5 * 1024 * 1024

FORMATOS_IMAGEN_PERMITIDOS = {
    "JPEG",
    "PNG",
    "WEBP",
}


def validar_imagen_producto(imagen):
    """
    Valida que la imagen del producto cumpla con
    los requisitos de tamaño y formato.
    """

    if imagen is None:
        return

    # Validar tamaño máximo de 5 MB
    if imagen.size > TAMANO_MAXIMO_IMAGEN:
        raise ValidationError(
            "La imagen no puede superar los 5 MB."
        )

    # Obtener formato real de la imagen
    formato = getattr(
        getattr(imagen, "image", None),
        "format",
        None,
    )

    # Validar formatos permitidos
    if formato not in FORMATOS_IMAGEN_PERMITIDOS:
        raise ValidationError(
            "El archivo debe ser una imagen JPG, PNG o WEBP válida."
        )