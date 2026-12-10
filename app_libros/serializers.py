from django.core.exceptions import ValidationError
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from .models import Categoria, Producto
from .validators import (
    PRECIO_MAXIMO,
    PRECIO_MINIMO,
    STOCK_MAXIMO,
    STOCK_MINIMO,
    validar_imagen_producto,
)


# ============================================================
# CAMPO PERSONALIZADO DE PRECIO
# ============================================================

@extend_schema_field(
    {
        "type": "string",
        "format": "decimal",
        "pattern": r"^\d{1,6}(?:\.\d{1,2})?$",
        "minimum": 1,
        "maximum": 999990,
        "description": (
            "Precio decimal entre 1.00 y 999990.00, inclusive. "
            "Máximo seis dígitos enteros y dos decimales."
        ),
    },
)
class PrecioProductoField(serializers.DecimalField):
    """
    Campo decimal para precios de productos.
    """
    pass


# ============================================================
# SERIALIZER DE CATEGORÍAS
# ============================================================

class CategoriaSerializer(serializers.ModelSerializer):

    class Meta:
        model = Categoria

        fields = (
            "id",
            "nombre",
            "slug",
            "activa",
        )

        read_only_fields = (
            "id",
        )


# ============================================================
# SERIALIZER DE PRODUCTOS
# ============================================================

class ProductoSerializer(serializers.ModelSerializer):

    categoria = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.filter(activa=True),

        error_messages={
            "required": "Selecciona una categoría activa.",
            "does_not_exist": (
                "Selecciona una categoría activa válida."
            ),
            "incorrect_type": (
                "Selecciona una categoría activa válida."
            ),
        },
    )

    categoria_nombre = serializers.CharField(
        source="categoria.nombre",
        read_only=True,
    )

    precio = PrecioProductoField(
        max_digits=8,
        decimal_places=2,
        min_value=PRECIO_MINIMO,
        max_value=PRECIO_MAXIMO,

        error_messages={
            "required": "El precio es obligatorio.",

            "invalid": (
                "Ingresa un precio decimal válido."
            ),

            "min_value": (
                "El precio debe estar entre $1 y $999.990."
            ),

            "max_value": (
                "El precio debe estar entre $1 y $999.990."
            ),

            "max_digits": (
                "El precio no puede superar $999.990."
            ),

            "max_decimal_places": (
                "El precio admite como máximo 2 decimales."
            ),

            "max_whole_digits": (
                "El precio no puede superar $999.990."
            ),
        },
    )

    imagen_url = serializers.SerializerMethodField()

    class Meta:
        model = Producto

        fields = (
            "id",
            "nombre",
            "descripcion",
            "categoria",
            "categoria_nombre",
            "precio",
            "stock",
            "imagen",
            "imagen_url",
            "activo",
            "creado_en",
            "actualizado_en",
        )

        read_only_fields = (
            "id",
            "categoria_nombre",
            "imagen_url",
            "creado_en",
            "actualizado_en",
        )

        extra_kwargs = {
            "nombre": {
                "min_length": 2,
                "max_length": 120,

                "error_messages": {
                    "required": (
                        "El nombre del producto es obligatorio."
                    ),
                    "blank": (
                        "El nombre del producto es obligatorio."
                    ),
                    "min_length": (
                        "El nombre debe tener entre 2 y 120 caracteres."
                    ),
                    "max_length": (
                        "El nombre debe tener entre 2 y 120 caracteres."
                    ),
                },
            },

            "descripcion": {
                "min_length": 10,
                "max_length": 200,

                "error_messages": {
                    "required": "La descripción es obligatoria.",
                    "blank": "La descripción es obligatoria.",
                    "min_length": (
                        "La descripción debe tener entre 10 y 200 caracteres."
                    ),
                    "max_length": (
                        "La descripción debe tener entre 10 y 200 caracteres."
                    ),
                },
            },

            "stock": {
                "min_value": STOCK_MINIMO,
                "max_value": STOCK_MAXIMO,

                "error_messages": {
                    "required": "El stock es obligatorio.",
                    "invalid": (
                        "El stock debe ser un número entero."
                    ),
                    "min_value": (
                        "El stock debe estar entre 0 y 999 unidades."
                    ),
                    "max_value": (
                        "El stock debe estar entre 0 y 999 unidades."
                    ),
                },
            },

            "imagen": {
                "error_messages": {
                    "invalid_image": (
                        "El archivo debe ser una imagen "
                        "JPG, PNG o WEBP válida."
                    ),
                },
            },
        }

    # ========================================================
    # URL DE IMAGEN
    # ========================================================

    @extend_schema_field(
        serializers.URLField(allow_null=True)
    )
    def get_imagen_url(self, producto):

        if not producto.imagen:
            return None

        request = self.context.get("request")

        if request:
            return request.build_absolute_uri(
                producto.imagen.url
            )

        return producto.imagen.url

    # ========================================================
    # VALIDACIÓN DE IMAGEN
    # ========================================================

    def validate_imagen(self, imagen):

        try:
            validar_imagen_producto(imagen)

        except ValidationError as error:
            raise serializers.ValidationError(
                error.messages
            ) from error

        return imagen


# ============================================================
# SERIALIZER PARA DOCUMENTAR SOLICITUDES
# ============================================================

class ProductoRequestSchemaSerializer(ProductoSerializer):

    precio = serializers.DecimalField(
        max_digits=8,
        decimal_places=2,
        min_value=PRECIO_MINIMO,
        max_value=PRECIO_MAXIMO,
        coerce_to_string=False,
    )


# ============================================================
# RESPUESTA DEL LISTADO DE PRODUCTOS
# ============================================================

class ListaProductosRespuestaSerializer(serializers.Serializer):

    cantidad = serializers.IntegerField()

    resultados = ProductoSerializer(
        many=True
    )


# ============================================================
# RESPUESTA DE CREACIÓN Y ACTUALIZACIÓN
# ============================================================

class ProductoRespuestaSerializer(serializers.Serializer):

    mensaje = serializers.CharField()

    producto = ProductoSerializer()