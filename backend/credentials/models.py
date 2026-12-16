import json

from cryptography.fernet import Fernet
from django.conf import settings
from django.db import models


class Credential(models.Model):

    class CredentialType(models.TextChoices):
        API_KEY = "api_key", "API Key"
        PASSWORD = "password", "Password"
        BEARER_TOKEN = "bearer_token", "Bearer Token"
        BASIC_AUTH = "basic_auth", "Basic Authentication"
        CUSTOM = "custom", "Custom"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="credentials",
    )

    name = models.CharField(max_length=150)

    credential_type = models.CharField(
        max_length=30,
        choices=CredentialType.choices,
    )

    encrypted_data = models.TextField(editable=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

        constraints = [
            models.UniqueConstraint(
                fields=["owner", "name"],
                name="unique_owner_credential_name",
            ),
        ]

    def set_secret(self, data):

        if not settings.FERNET_KEY:
            raise ValueError("Encryption key is not configured.")

        cipher = Fernet(
            settings.FERNET_KEY.encode()
        )

        raw_data = json.dumps(data).encode()

        self.encrypted_data = cipher.encrypt(
            raw_data
        ).decode()

    def get_secret(self):

        if not settings.FERNET_KEY:
            raise ValueError("Encryption key is not configured.")

        cipher = Fernet(
            settings.FERNET_KEY.encode()
        )

        decrypted_data = cipher.decrypt(
            self.encrypted_data.encode()
        )

        return json.loads(decrypted_data.decode())

    def __str__(self):
        return self.name