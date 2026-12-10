from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from .models import Categoria, Producto
from .validators import validar_imagen_producto


# ============================================================
# LÍMITES DE PRODUCTOS
# ============================================================

PRECIO_MINIMO = Decimal("1.00")
PRECIO_MAXIMO = Decimal("999990.00")

STOCK_MINIMO = 0
STOCK_MAXIMO = 999


# ============================================================
# FORMULARIO DE PRODUCTOS
# ============================================================

class ProductoForm(forms.ModelForm):

    # --------------------------------------------------------
    # NOMBRE
    # --------------------------------------------------------

    nombre = forms.CharField(
        min_length=2,
        max_length=120,
        strip=True,

        error_messages={
            "required": "El nombre del producto es obligatorio.",
            "min_length": (
                "El nombre debe tener entre 2 y 120 caracteres."
            ),
            "max_length": (
                "El nombre debe tener entre 2 y 120 caracteres."
            ),
        },

        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "minlength": 2,
                "maxlength": 120,
                "placeholder": "Nombre del producto",
            }
        ),
    )

    # --------------------------------------------------------
    # DESCRIPCIÓN
    # --------------------------------------------------------

    descripcion = forms.CharField(
        min_length=10,
        max_length=200,
        strip=True,

        error_messages={
            "required": "La descripción es obligatoria.",
            "min_length": (
                "La descripción debe tener entre 10 y 200 caracteres."
            ),
            "max_length": (
                "La descripción debe tener entre 10 y 200 caracteres."
            ),
        },

        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "minlength": 10,
                "maxlength": 200,
                "placeholder": "Descripción del producto",
            }
        ),
    )

    # --------------------------------------------------------
    # CATEGORÍA
    # --------------------------------------------------------

    categoria = forms.ModelChoiceField(
        queryset=Categoria.objects.filter(activa=True),

        error_messages={
            "required": "Selecciona una categoría activa.",
            "invalid_choice": (
                "Selecciona una categoría activa válida."
            ),
        },

        widget=forms.Select(
            attrs={
                "class": "form-select",
            }
        ),
    )

    # --------------------------------------------------------
    # PRECIO
    # --------------------------------------------------------

    precio = forms.DecimalField(
        max_digits=8,
        decimal_places=2,

        min_value=PRECIO_MINIMO,
        max_value=PRECIO_MAXIMO,

        error_messages={
            "required": "El precio es obligatorio.",

            "invalid": (
                "Ingresa un precio válido. "
                "Ejemplo: 12990."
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

        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "min": "1",
                "max": "999990",
                "step": "0.01",
                "inputmode": "decimal",
                "placeholder": "Ejemplo: 12990",
            }
        ),
    )

    # --------------------------------------------------------
    # STOCK
    # --------------------------------------------------------

    stock = forms.IntegerField(
        min_value=STOCK_MINIMO,
        max_value=STOCK_MAXIMO,

        error_messages={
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

        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "min": STOCK_MINIMO,
                "max": STOCK_MAXIMO,
                "step": 1,
                "inputmode": "numeric",
                "placeholder": "Ejemplo: 25",
            }
        ),
    )

    # --------------------------------------------------------
    # IMAGEN
    # --------------------------------------------------------

    imagen = forms.ImageField(
        required=False,

        error_messages={
            "invalid_image": (
                "El archivo debe ser una imagen "
                "JPG, PNG o WEBP válida."
            ),
        },

        widget=forms.ClearableFileInput(
            attrs={
                "class": "form-control",
                "accept": "image/jpeg,image/png,image/webp",
            }
        ),
    )

    # --------------------------------------------------------
    # CONFIGURACIÓN DEL MODELO
    # --------------------------------------------------------

    class Meta:

        model = Producto

        fields = (
            "nombre",
            "descripcion",
            "categoria",
            "precio",
            "stock",
            "imagen",
            "activo",
        )

        widgets = {
            "activo": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
        }

    # --------------------------------------------------------
    # INICIALIZACIÓN
    # --------------------------------------------------------

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        # Permite conservar la categoría actual al editar,
        # incluso si posteriormente fue desactivada.

        if self.instance.pk and self.instance.categoria_id:

            self.fields["categoria"].queryset |= (
                Categoria.objects.filter(
                    pk=self.instance.categoria_id
                )
            )

    # --------------------------------------------------------
    # VALIDACIÓN DE IMAGEN
    # --------------------------------------------------------

    def clean_imagen(self):

        imagen = self.cleaned_data.get("imagen")

        if isinstance(imagen, UploadedFile):

            try:
                validar_imagen_producto(imagen)

            except ValidationError as error:

                raise forms.ValidationError(
                    error.messages
                ) from error

        return imagen


# Alias de compatibilidad
LibroForm = ProductoForm