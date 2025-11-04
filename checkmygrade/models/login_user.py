from __future__ import annotations
from dataclasses import dataclass
from typing import ClassVar, Dict, TYPE_CHECKING
from services import security
if TYPE_CHECKING:
    from services.storage import StorageManager

@dataclass(slots=True)
class LoginUser:
    email_id: str
    password: str
    role: str
    _storage: ClassVar['StorageManager' | None] = None

    def __post_init__(self) -> None:
        self.email_id = self.email_id.strip().lower()
        self.role = self.role.strip().lower()

    @classmethod
    def bind_storage(cls, storage: 'StorageManager') -> None:
        cls._storage = storage

    @staticmethod
    def from_dict(payload: Dict[str, str]) -> 'LoginUser':
        decrypted = security.decrypt_password(payload['Password'])
        return LoginUser(email_id=payload['User_id'], password=decrypted, role=payload['Role'])

    def to_dict(self) -> Dict[str, str]:
        return {'User_id': self.email_id, 'Password': self.encrypt_password(), 'Role': self.role}

    def encrypt_password(self) -> str:
        return security.encrypt_password(self.password)

    @staticmethod
    def decrypt_password(ciphertext: str) -> str:
        return security.decrypt_password(ciphertext)

    def login(self, candidate_password: str) -> bool:
        return self.password == candidate_password

    def logout(self) -> str:
        return f'{self.email_id} logged out.'

    def change_password(self, new_password: str) -> None:
        storage = self._require_storage()
        self.password = new_password
        storage.update_login_user(self.email_id, {'password': new_password})

    @classmethod
    def _require_storage(cls) -> 'StorageManager':
        if cls._storage is None:
            raise RuntimeError('Storage manager not bound to LoginUser model.')
        return cls._storage

    def __repr__(self) -> str:
        return f'LoginUser(email_id={self.email_id!r}, role={self.role!r})'
