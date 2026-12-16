from cryptography.fernet import Fernet, InvalidToken

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from .models import Credential


User = get_user_model()


class CredentialEncryptionTests(TestCase):

    def setUp(self):

        self.encryption_key = (
            Fernet.generate_key().decode()
        )

        self.settings_override = override_settings(
            FERNET_KEY=self.encryption_key
        )

        self.settings_override.enable()

        self.addCleanup(
            self.settings_override.disable
        )

        self.user = User.objects.create_user(
            username="credential_test_user",
            password="CredentialTest@123",
        )

        self.secret = {
            "api_key": "sample-test-api-key"
        }

        self.credential = Credential(
            owner=self.user,
            name="Test API Credential",
            credential_type="api_key",
        )

        self.credential.set_secret(
            self.secret
        )

        self.credential.save()

    def test_secret_is_encrypted(self):

        self.assertNotIn(
            self.secret["api_key"],
            self.credential.encrypted_data,
        )

        self.assertTrue(
            self.credential.encrypted_data
        )

    def test_secret_can_be_decrypted(self):

        result = self.credential.get_secret()

        self.assertEqual(
            result,
            self.secret,
        )

    def test_encryption_persists_in_database(self):

        saved_credential = (
            Credential.objects.get(
                pk=self.credential.pk
            )
        )

        self.assertNotIn(
            self.secret["api_key"],
            saved_credential.encrypted_data,
        )

        self.assertEqual(
            saved_credential.get_secret(),
            self.secret,
        )

    def test_wrong_encryption_key_is_rejected(self):

        wrong_key = (
            Fernet.generate_key().decode()
        )

        with override_settings(
            FERNET_KEY=wrong_key
        ):

            with self.assertRaises(InvalidToken):

                self.credential.get_secret()

    def test_missing_encryption_key_is_rejected(self):

        with override_settings(FERNET_KEY=""):

            with self.assertRaises(ValueError):

                self.credential.set_secret(
                    self.secret
                )

    def test_tampered_ciphertext_is_rejected(self):

        self.credential.encrypted_data = (
            "invalid-ciphertext"
        )

        with self.assertRaises(InvalidToken):

            self.credential.get_secret()