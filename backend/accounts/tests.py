from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


User = get_user_model()


class AuthenticationTests(APITestCase):

    def setUp(self):

        self.password = "DemoTest@98765"

        self.user = User.objects.create_user(
            username="test_user",
            email="test@example.test",
            password=self.password,
        )

        self.register_url = "/api/auth/register/"
        self.login_url = "/api/auth/login/"
        self.logout_url = "/api/auth/logout/"
        self.me_url = "/api/auth/me/"

    def registration_data(self):

        return {
            "username": "new_user",
            "email": "new@example.test",
            "password": "SecureDemo@56789",
            "confirm_password": "SecureDemo@56789",
        }

    def authenticate_client(self):

        token, _ = Token.objects.get_or_create(
            user=self.user
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {token.key}"
        )

        return token

    def test_register_success(self):

        response = self.client.post(
            self.register_url,
            self.registration_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertIn("token", response.data)

        user = User.objects.get(
            username="new_user"
        )

        self.assertTrue(
            user.check_password("SecureDemo@56789")
        )

        self.assertNotEqual(
            user.password,
            "SecureDemo@56789",
        )

        self.assertNotIn(
            "password",
            response.data["user"],
        )

    def test_duplicate_username(self):

        data = self.registration_data()
        data["username"] = "test_user"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_password_mismatch(self):

        data = self.registration_data()
        data["confirm_password"] = "Different@123"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_weak_password(self):

        data = self.registration_data()

        data["password"] = "12345678"
        data["confirm_password"] = "12345678"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_login_success(self):

        response = self.client.post(
            self.login_url,
            {
                "username": "test_user",
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("token", response.data)

        self.assertEqual(
            response.data["user"]["username"],
            "test_user",
        )

    def test_invalid_login(self):

        response = self.client.post(
            self.login_url,
            {
                "username": "test_user",
                "password": "IncorrectPassword",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_inactive_user_login(self):

        self.user.is_active = False
        self.user.save()

        response = self.client.post(
            self.login_url,
            {
                "username": "test_user",
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_current_user_authenticated(self):

        self.authenticate_client()

        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["username"],
            "test_user",
        )

        self.assertNotIn(
            "password",
            response.data,
        )

    def test_current_user_unauthenticated(self):

        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_logout(self):

        self.authenticate_client()

        response = self.client.post(
            self.logout_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(
            Token.objects.filter(
                user=self.user
            ).exists()
        )

        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_registration_cannot_grant_admin_access(self):

        data = self.registration_data()

        data["is_staff"] = True
        data["is_superuser"] = True

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        user = User.objects.get(
            username="new_user"
        )

        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)