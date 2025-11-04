from __future__ import annotations
from dataclasses import dataclass
from typing import Any, ClassVar, Dict, Optional, TYPE_CHECKING
if TYPE_CHECKING:
    from services.storage import StorageManager
    from models.course import Course
    from models.student import Student

@dataclass(slots=True)
class Professor:
    professor_id: str
    professor_name: str
    rank: str
    course_id: str
    email_address: str
    _storage: ClassVar['StorageManager' | None] = None

    def __post_init__(self) -> None:
        self.email_address = self.email_address.strip().lower()
        self.professor_id = self.professor_id.strip().lower()
        self.professor_name = self.professor_name.strip().title()
        self.rank = self.rank.strip().title()
        self.course_id = self.course_id.strip().upper()

    @classmethod
    def bind_storage(cls, storage: 'StorageManager') -> None:
        cls._storage = storage

    @staticmethod
    def from_dict(payload: Dict[str, str]) -> 'Professor':
        return Professor(professor_id=payload['Professor_id'], professor_name=payload['Professor_name'], rank=payload['Rank'], course_id=payload['Course_id'], email_address=payload['email_address'])

    def to_dict(self) -> Dict[str, str]:
        return {'Professor_id': self.professor_id, 'Professor_name': self.professor_name, 'Rank': self.rank, 'Course_id': self.course_id, 'email_address': self.email_address}

    def professors_details(self) -> str:
        return f'Professor: {self.professor_name} ({self.email_address})\nRank: {self.rank}\nCourse: {self.course_id}'

    def add_new_professor(self) -> None:
        storage = self._require_storage()
        storage.add_professor(self)

    def delete_professor(self) -> None:
        storage = self._require_storage()
        storage.delete_professor(self.professor_id)

    def modify_professor_details(self, **updates: Any) -> 'Professor':
        storage = self._require_storage()
        return storage.update_professor(self.professor_id, updates)

    def show_course_details_by_professor(self) -> Optional['Course']:
        storage = self._require_storage()
        return storage.get_course(self.course_id)

    def list_students(self) -> list['Student']:
        storage = self._require_storage()
        return storage.students_by_course(self.course_id)

    @classmethod
    def _require_storage(cls) -> 'StorageManager':
        if cls._storage is None:
            raise RuntimeError('Storage manager not bound to Professor model.')
        return cls._storage

    def __repr__(self) -> str:
        return f'Professor(id={self.professor_id!r}, name={self.professor_name!r}, course_id={self.course_id!r})'
