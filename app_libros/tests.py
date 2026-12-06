from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Producto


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
