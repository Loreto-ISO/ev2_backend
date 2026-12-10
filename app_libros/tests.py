from io import BytesIO

from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from .forms import ProductoForm
from .models import Categoria, Producto
from .serializers import ProductoSerializer
from .validators import TAMANO_MAXIMO_IMAGEN, validar_imagen_producto


class AdministracionWebTests(TestCase):
    def setUp(self):
        self.administrador = User.objects.create_user(
            username="admin_test",
            password="test-password",
            is_staff=True,
        )
        self.categoria = Categoria.objects.create(
            nombre="Libros",
            slug="libros",
        )
        self.producto = Producto.objects.create(
            nombre="Libro de prueba",
            descripcion="Descripción válida para el producto de prueba.",
            categoria=self.categoria,
            precio="12.50",
            stock=3,
            activo=True,
        )
        self.client.force_login(self.administrador)

    def datos_edicion(self, **datos):
        valores = {
            "nombre": self.producto.nombre,
            "descripcion": self.producto.descripcion,
            "categoria": self.categoria.id,
            "precio": "12.50",
            "stock": "3",
            "activo": "0",
        }
        valores.update(datos)
        return valores

    def datos_creacion(self, **datos):
        valores = {
            "nombre": "Producto de prueba",
            "descripcion": "Descripción válida del producto.",
            "categoria": self.categoria.id,
            "precio": "12.50",
            "stock": "3",
        }
        valores.update(datos)
        return valores

    def crear_desde_web(self, **datos):
        return self.client.post(
            reverse("crear_libro"),
            self.datos_creacion(**datos),
        )

    def test_checkbox_desmarcado_desactiva_producto(self):
        respuesta = self.client.post(
            reverse("editar_libro", args=[self.producto.id]),
            self.datos_edicion(),
        )

        self.assertRedirects(respuesta, reverse("admin_panel"))
        self.producto.refresh_from_db()
        self.assertFalse(self.producto.activo)

    def test_checkbox_marcado_prevalece_sobre_valor_oculto(self):
        respuesta = self.client.post(
            reverse("editar_libro", args=[self.producto.id]),
            self.datos_edicion(activo=["0", "1"]),
        )

        self.assertRedirects(respuesta, reverse("admin_panel"))
        self.producto.refresh_from_db()
        self.assertTrue(self.producto.activo)

    def test_editar_sin_imagen_nueva_conserva_imagen_actual(self):
        Producto.objects.filter(pk=self.producto.pk).update(
            imagen="productos/existente.jpg",
        )

        respuesta = self.client.post(
            reverse("editar_libro", args=[self.producto.id]),
            self.datos_edicion(),
        )

        self.assertRedirects(respuesta, reverse("admin_panel"))
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.imagen.name, "productos/existente.jpg")

    def test_logout_web_requiere_post(self):
        respuesta_get = self.client.get(reverse("logout_usuario"))

        self.assertEqual(respuesta_get.status_code, 405)
        self.assertTrue(
            self.client.session.get("_auth_user_id"),
        )

        respuesta_post = self.client.post(reverse("logout_usuario"))

        self.assertRedirects(respuesta_post, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_paginas_web_crud_y_catalogo_cargan(self):
        rutas = (
            reverse("inicio"),
            reverse("catalogo"),
            reverse("detalle_producto", args=[self.producto.id]),
            reverse("admin_panel"),
            reverse("crear_libro"),
            reverse("editar_libro", args=[self.producto.id]),
            reverse("eliminar_libro", args=[self.producto.id]),
        )

        for ruta in rutas:
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta).status_code, 200)

    def test_web_acepta_los_limites_de_stock(self):
        for stock in (0, 999):
            with self.subTest(stock=stock):
                respuesta = self.crear_desde_web(stock=str(stock))
                self.assertRedirects(respuesta, reverse("admin_panel"))

    def test_web_conserva_datos_cuando_rechaza_un_valor(self):
        respuesta = self.crear_desde_web(
            nombre="Producto conservado",
            descripcion="Descripcion que debe conservarse.",
            categoria=str(self.categoria.id),
            precio="55.25",
            stock="1000",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'value="Producto conservado"')
        self.assertContains(respuesta, "Descripcion que debe conservarse.")
        self.assertContains(respuesta, 'value="55.25"')
        self.assertContains(respuesta, 'value="1000"')

    def test_web_al_crear_conserva_producto_activo(self):
        respuesta = self.crear_desde_web(activo="0")

        self.assertRedirects(respuesta, reverse("admin_panel"))
        producto_creado = (
            Producto.objects.exclude(pk=self.producto.pk)
            .latest("pk")
        )
        self.assertTrue(producto_creado.activo)

    def test_web_acepta_longitudes_maximas_del_modelo(self):
        respuesta = self.crear_desde_web(
            nombre="N" * 120,
            descripcion="D" * 200,
            precio="999990.00",
            stock="999",
        )

        self.assertRedirects(respuesta, reverse("admin_panel"))

    def test_web_rechaza_stock_fuera_de_rango_o_no_entero(self):
        for stock in ("-1", "1000", "1000000", "1.5", "mucho"):
            with self.subTest(stock=stock):
                respuesta = self.crear_desde_web(stock=stock)
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(
                    respuesta,
                    "El stock debe",
                )
                self.assertContains(respuesta, f'value="{stock}"')
                self.assertNotContains(respuesta, "Ensure this value")

    def test_web_acepta_limites_de_precio(self):
        for precio in ("1.00", "999990.00"):
            with self.subTest(precio=precio):
                respuesta = self.crear_desde_web(precio=precio)
                self.assertRedirects(respuesta, reverse("admin_panel"))

    def test_web_rechaza_precio_invalido(self):
        for precio in ("0", "-1", "999991.00", "abc", "1.999"):
            with self.subTest(precio=precio):
                respuesta = self.crear_desde_web(precio=precio)
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, "precio")

    def test_web_rechaza_nombre_y_descripcion_fuera_de_rango(self):
        casos = (
            {"nombre": "X"},
            {"nombre": "   "},
            {"nombre": "N" * 1000},
            {"descripcion": "corta"},
            {"descripcion": " " * 12},
            {"descripcion": "x" * 201},
        )

        for datos in casos:
            with self.subTest(datos=datos):
                respuesta = self.crear_desde_web(**datos)
                self.assertEqual(respuesta.status_code, 200)

    def test_web_rechaza_categoria_inexistente_o_inactiva(self):
        categoria_inactiva = Categoria.objects.create(
            nombre="Inactiva",
            slug="inactiva",
            activa=False,
        )

        for categoria_id in ("invalido", "999999", categoria_inactiva.id):
            with self.subTest(categoria=categoria_id):
                respuesta = self.crear_desde_web(
                    categoria=str(categoria_id),
                )
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, "categoría")

    def test_admin_rechaza_stock_fuera_del_limite(self):
        administrador = User.objects.create_superuser(
            username="root_test",
            password="test-password",
            email="root@example.invalid",
        )
        self.client.force_login(administrador)

        respuesta = self.client.post(
            reverse("admin:app_libros_producto_add"),
            self.datos_creacion(stock="1000", activo="on"),
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "El stock debe estar entre 0 y 999",)
        self.assertEqual(Producto.objects.count(), 1)

    def test_api_acepta_limites_de_stock_y_precio(self):
        cliente_api = APIClient()
        cliente_api.force_authenticate(self.administrador)

        for stock, precio in ((0, "1.00"), (999, "999990.00")):
            with self.subTest(stock=stock, precio=precio):
                respuesta = cliente_api.post(
                    reverse("api_productos"),
                    self.datos_creacion(
                        stock=stock,
                        precio=precio,
                    ),
                    format="json",
                )
                self.assertEqual(respuesta.status_code, 201)
                self.assertIn("producto", respuesta.data)
                self.assertEqual(
                    respuesta.data["producto"]["precio"],
                    precio,
                )

        respuesta_longitudes = cliente_api.post(
            reverse("api_productos"),
            self.datos_creacion(
                nombre="N" * 120,
                descripcion="D" * 200,
                stock=999,
                precio="999990.00",
            ),
            format="json",
        )
        self.assertEqual(respuesta_longitudes.status_code, 201)

    def test_api_rechaza_stock_invalido_con_envoltorio_actual(self):
        cliente_api = APIClient()
        cliente_api.force_authenticate(self.administrador)

        for stock in (-1, 1000, 1000000, "1.5", "mucho"):
            with self.subTest(stock=stock):
                respuesta = cliente_api.post(
                    reverse("api_productos"),
                    self.datos_creacion(stock=stock),
                    format="json",
                )
                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(
                    respuesta.data["error"],
                    "Los datos enviados no son válidos.",
                )
                self.assertIn("stock", respuesta.data["detalles"])
                mensaje = " ".join(respuesta.data["detalles"]["stock"])
                self.assertIn("stock", mensaje.lower())
                self.assertNotIn("Ensure this value", mensaje)
                self.assertNotIn(
                    "A valid integer is required",
                    mensaje,
                )

    def test_api_rechaza_precio_nombre_descripcion_y_categoria_invalidos(self):
        cliente_api = APIClient()
        cliente_api.force_authenticate(self.administrador)
        casos = (
            {"precio": "0"},
            {"precio": "-1"},
            {"precio": "999991.00"},
            {"precio": "no-decimal"},
            {"nombre": "X"},
            {"nombre": "N" * 1000},
            {"descripcion": "corta"},
            {"categoria": 999999},
            {"categoria": "no-id"},
        )

        for datos in casos:
            with self.subTest(datos=datos):
                respuesta = cliente_api.post(
                    reverse("api_productos"),
                    self.datos_creacion(**datos),
                    format="json",
                )
                self.assertEqual(respuesta.status_code, 400)
                self.assertIn("error", respuesta.data)
                self.assertIn("detalles", respuesta.data)
                campo = next(iter(datos))
                self.assertIn(campo, respuesta.data["detalles"])
                mensaje = " ".join(respuesta.data["detalles"][campo])
                self.assertNotIn("Ensure this value", mensaje)
                self.assertNotIn("Invalid pk", mensaje)

    def test_api_rechaza_categoria_inactiva_y_patch_fuera_de_limite(self):
        categoria_inactiva = Categoria.objects.create(
            nombre="API inactiva",
            slug="api-inactiva",
            activa=False,
        )
        cliente_api = APIClient()
        cliente_api.force_authenticate(self.administrador)

        respuesta_categoria = cliente_api.post(
            reverse("api_productos"),
            self.datos_creacion(categoria=categoria_inactiva.id),
            format="json",
        )
        respuesta_stock = cliente_api.patch(
            reverse("api_producto_detalle", args=[self.producto.id]),
            {"stock": 1000},
            format="json",
        )

        self.assertEqual(respuesta_categoria.status_code, 400)
        self.assertEqual(respuesta_stock.status_code, 400)
        self.assertIn("categoria", respuesta_categoria.data["detalles"])
        self.assertIn("stock", respuesta_stock.data["detalles"])

    def test_api_requiere_token_y_las_mutaciones_requieren_staff(self):
        respuesta_sin_token = APIClient().get(reverse("api_productos"))
        cliente = User.objects.create_user(
            username="cliente_api",
            password="test-password",
        )
        cliente_api = APIClient()
        cliente_api.force_authenticate(cliente)
        respuesta_sin_permiso = cliente_api.post(
            reverse("api_productos"),
            self.datos_creacion(),
            format="json",
        )

        self.assertEqual(respuesta_sin_token.status_code, 401)
        self.assertEqual(respuesta_sin_permiso.status_code, 403)

    def test_api_producto_inexistente_devuelve_404(self):
        cliente_api = APIClient()
        cliente_api.force_authenticate(self.administrador)

        respuesta = cliente_api.get(
            reverse("api_producto_detalle", args=[999999]),
        )

        self.assertEqual(respuesta.status_code, 404)

    def test_imagen_valida_se_acepta_y_archivos_invalidos_se_rechazan(self):
        buffer = BytesIO()
        Image.new("RGB", (2, 2), color="white").save(buffer, format="PNG")
        contenido_png = buffer.getvalue()
        datos = self.datos_creacion()

        formulario = ProductoForm(
            data=datos,
            files={
                "imagen": SimpleUploadedFile(
                    "producto.png",
                    contenido_png,
                    content_type="image/png",
                ),
            },
        )
        serializer = ProductoSerializer(
            data={
                **datos,
                "imagen": SimpleUploadedFile(
                    "producto.png",
                    contenido_png,
                    content_type="image/png",
                ),
            },
        )

        self.assertTrue(formulario.is_valid(), formulario.errors)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        formulario_invalido = ProductoForm(
            data=datos,
            files={
                "imagen": SimpleUploadedFile(
                    "producto.jpg",
                    b"esto no es una imagen",
                    content_type="image/jpeg",
                ),
            },
        )
        self.assertFalse(formulario_invalido.is_valid())
        self.assertIn("imagen", formulario_invalido.errors)

    def test_api_rechaza_archivo_corrupto_o_formato_no_permitido(self):
        buffer = BytesIO()
        Image.new("RGB", (2, 2), color="white").save(buffer, format="GIF")
        contenido_gif = buffer.getvalue()
        datos = self.datos_creacion()

        archivo_corrupto = ProductoSerializer(
            data={
                **datos,
                "imagen": SimpleUploadedFile(
                    "corrupta.png",
                    b"no es una imagen",
                    content_type="image/png",
                ),
            },
        )
        formato_no_permitido = ProductoSerializer(
            data={
                **datos,
                "imagen": SimpleUploadedFile(
                    "producto.gif",
                    contenido_gif,
                    content_type="image/gif",
                ),
            },
        )

        self.assertFalse(archivo_corrupto.is_valid())
        self.assertFalse(formato_no_permitido.is_valid())
        self.assertIn("imagen", archivo_corrupto.errors)
        self.assertIn("imagen", formato_no_permitido.errors)

    def test_imagen_de_mas_de_5_mb_se_rechaza(self):
        archivo_grande = SimpleUploadedFile(
            "grande.jpg",
            b"x" * (TAMANO_MAXIMO_IMAGEN + 1),
            content_type="image/jpeg",
        )

        with self.assertRaises(ValidationError):
            validar_imagen_producto(archivo_grande)
