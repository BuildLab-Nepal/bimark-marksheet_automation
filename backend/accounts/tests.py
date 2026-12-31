from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class AuthenticationTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.staff = user_model.objects.create_user(username="staff", password="correct-password", is_staff=True)
        self.regular_user = user_model.objects.create_user(username="student", password="correct-password")

    def test_staff_can_login_get_profile_and_logout(self):
        login_response = self.client.post(
            "/api/auth/login/",
            {"username": "staff", "password": "correct-password"},
            format="json",
        )
        self.assertEqual(login_response.status_code, 200)
        token = login_response.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

        me_response = self.client.get("/api/auth/me/")
        self.assertEqual(me_response.status_code, 200)
        self.assertTrue(me_response.data["user"]["is_staff"])

        logout_response = self.client.post("/api/auth/logout/")
        self.assertEqual(logout_response.status_code, 204)
        self.assertFalse(Token.objects.filter(user=self.staff).exists())

    def test_wrong_password_is_rejected(self):
        response = self.client.post(
            "/api/auth/login/",
            {"username": "staff", "password": "wrong"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("wrong", str(response.data))

    def test_non_staff_user_is_rejected(self):
        response = self.client.post(
            "/api/auth/login/",
            {"username": "student", "password": "correct-password"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)
