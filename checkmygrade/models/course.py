from __future__ import annotations
from dataclasses import dataclass
from typing import Any, ClassVar, Dict, TYPE_CHECKING
if TYPE_CHECKING:
    from services.storage import StorageManager

@dataclass(slots=True)
class Course:
    course_id: str
    course_name: str
    description: str
    credits: int
    _storage: ClassVar['StorageManager' | None] = None

    def __post_init__(self) -> None:
        self.course_id = self.course_id.strip().upper()
        self.course_name = self.course_name.strip()
        if isinstance(self.credits, str):
            self.credits = int(self.credits)

    @classmethod
    def bind_storage(cls, storage: 'StorageManager') -> None:
        cls._storage = storage

    @staticmethod
    def from_dict(payload: Dict[str, str]) -> 'Course':
        return Course(course_id=payload['Course_id'], course_name=payload['Course_name'], description=payload['Description'], credits=int(payload['Credits']))

    def to_dict(self) -> Dict[str, str]:
        return {'Course_id': self.course_id, 'Course_name': self.course_name, 'Description': self.description, 'Credits': str(self.credits)}

    def display_courses(self) -> str:
        return f'{self.course_id}: {self.course_name} ({self.credits} credits)\n{self.description}'

    def add_new_course(self) -> None:
        storage = self._require_storage()
        storage.add_course(self)

    def delete_new_course(self) -> None:
        storage = self._require_storage()
        storage.delete_course(self.course_id)

    def modify_course(self, **updates: Any) -> 'Course':
        storage = self._require_storage()
        return storage.update_course(self.course_id, updates)

    @classmethod
    def _require_storage(cls) -> 'StorageManager':
        if cls._storage is None:
            raise RuntimeError('Storage manager not bound to Course model.')
        return cls._storage

    def __repr__(self) -> str:
        return f'Course(course_id={self.course_id!r}, course_name={self.course_name!r}, credits={self.credits!r})'
