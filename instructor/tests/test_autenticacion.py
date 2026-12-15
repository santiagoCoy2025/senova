from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from cuentas.forms import CrearUsuarioForm


class AuthFlowTests(TestCase):
    def setUp(self):
        Group.objects.get_or_create(name="usuario")

    def test_login_and_registration_passwords_can_be_revealed(self):
        login = self.client.get(reverse("login"))
        register = self.client.get(reverse("register"))
        self.assertContains(login, 'data-password-toggle="password"')
        self.assertContains(login, 'data-caps-lock')
        self.assertContains(login, 'data-caps-lock-warning')
        self.assertContains(register, 'data-password-toggle="password1"')
        self.assertContains(register, 'data-password-toggle="password2"')
        self.assertContains(register, 'role="progressbar"')
        self.assertContains(register, 'aria-valuenow="0"')
        self.assertContains(register, 'aria-valuetext="Sin contraseña"')
        self.assertContains(register, 'data-username-check="/register/username/"')
        self.assertContains(register, 'data-username-status')

    def test_username_availability_check(self):
        User.objects.create_user("ocupado", email="ocupado@example.com", password="ClaveSegura42!")
        available = self.client.get(reverse("check_username"), {"username": "nuevo"})
        taken = self.client.get(reverse("check_username"), {"username": "ocupado"})
        taken_different_case = self.client.get(reverse("check_username"), {"username": "OCUPADO"})
        invalid = self.client.get(reverse("check_username"), {"username": "nombre con espacios"})
        empty = self.client.get(reverse("check_username"))

        self.assertEqual(available.status_code, 200)
        self.assertTrue(available.json()["available"])
        self.assertEqual(taken.status_code, 200)
        self.assertFalse(taken.json()["available"])
        self.assertEqual(taken_different_case.status_code, 200)
        self.assertFalse(taken_different_case.json()["available"])
        self.assertEqual(invalid.status_code, 200)
        self.assertFalse(invalid.json()["available"])
        self.assertEqual(empty.status_code, 200)
        self.assertFalse(empty.json()["available"])

    def test_registration_rejects_username_with_different_case(self):
        User.objects.create_user("ocupado", email="ocupado@example.com", password="ClaveSegura42!")
        response = self.client.post(
            reverse("register"),
            {
                "username": "OCUPADO",
                "email": "nuevo@example.com",
                "password1": "Abcdef1!",
                "password2": "Abcdef1!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ese nombre de usuario ya está registrado.")
        self.assertFalse(User.objects.filter(username="OCUPADO").exists())

    def test_admin_user_creation_rejects_username_with_different_case(self):
        User.objects.create_user("ocupado", email="ocupado@example.com", password="ClaveSegura42!")
        form = CrearUsuarioForm(
            data={
                "username": "OCUPADO",
                "email": "nuevo@example.com",
                "first_name": "",
                "last_name": "",
                "password": "ClaveSegura42!",
                "password_confirm": "ClaveSegura42!",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("Ese nombre de usuario ya está registrado.", form.errors["username"])

    def test_register_and_login(self):
        resp = self.client.post(
            reverse("register"),
            {
                "username": "demo",
                "email": "demo@example.com",
                "password1": "Abcdef1!",
                "password2": "Abcdef1!",
            },
        )
        self.assertEqual(resp.status_code, 302)
        # Redirige al rol usuario por defecto
        self.assertEqual(resp.url, "/login/?created=1")

        # Logout y login
        self.client.post(reverse("logout"))
        resp = self.client.post(
            reverse("login"),
            {
                "username": "demo",
                "password": "Abcdef1!",
                "remember": "on",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.url.startswith("/usuario") or resp.url.startswith("/home"))

    def test_long_password_and_confirmation(self):
        data = {"username": "longpass", "email": "long@example.com", "password1": "LongPassword42!", "password2": ""}
        response = self.client.post(reverse("register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="longpass").exists())
        data["password2"] = data["password1"]
        self.assertEqual(self.client.post(reverse("register"), data).status_code, 302)
        self.assertTrue(self.client.login(username="longpass", password=data["password1"]))
