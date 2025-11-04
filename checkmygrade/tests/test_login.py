from __future__ import annotations
import csv
from services import security
from tests import CSVTestCase

class LoginTests(CSVTestCase):

    def setUp(self) -> None:
        super().setUp()
        self.storage = self.create_storage()

    def test_encrypt_decrypt_round_trip(self) -> None:
        user = self.storage.list_login_users()[0]
        encrypted = user.encrypt_password()
        decrypted = user.decrypt_password(encrypted)
        self.assertEqual(decrypted, user.password)

    def test_change_password_persists(self) -> None:
        user = self.storage.list_login_users()[0]
        old_password = user.password
        new_password = user.password + '!'
        user.change_password(new_password)
        refreshed = self.create_storage()
        self.assertIsNotNone(refreshed.authenticate_user(user.email_id, new_password))
        self.assertIsNone(refreshed.authenticate_user(user.email_id, old_password))
        with self.login_csv.open(newline='', encoding='utf-8') as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                if row['User_id'].strip().lower() == user.email_id:
                    self.assertNotEqual(row['Password'], new_password)
                    self.assertEqual(security.decrypt_password(row['Password']), new_password)
                    break
            else:
                self.fail('Updated user not found in login.csv')
