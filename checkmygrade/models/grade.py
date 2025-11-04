from __future__ import annotations
from dataclasses import dataclass
from typing import Any, ClassVar, Dict, Tuple, TYPE_CHECKING
if TYPE_CHECKING:
    from services.storage import StorageManager

@dataclass(slots=True)
class Grade:
    grade_id: str
    grade: str
    marks_range: Tuple[int, int]
    _storage: ClassVar['StorageManager' | None] = None

    def __post_init__(self) -> None:
        self.grade_id = self.grade_id.strip().upper()
        self.grade = self.grade.strip().upper()
        if isinstance(self.marks_range, str):
            start, end = self.marks_range.split('-')
            self.marks_range = (int(start), int(end))

    @classmethod
    def bind_storage(cls, storage: 'StorageManager') -> None:
        cls._storage = storage

    @staticmethod
    def from_dict(payload: Dict[str, str]) -> 'Grade':
        marks = payload['marks_range'].replace(' ', '')
        start, end = marks.split('-')
        return Grade(grade_id=payload['grade_id'], grade=payload['grade'], marks_range=(int(start), int(end)))

    def to_dict(self) -> Dict[str, str]:
        return {'grade_id': self.grade_id, 'grade': self.grade, 'marks_range': f'{self.marks_range[0]}-{self.marks_range[1]}'}

    def display_grade_report(self) -> str:
        return f'Grade ID: {self.grade_id}\nGrade: {self.grade}\nMarks Range: {self.marks_range[0]}-{self.marks_range[1]}'

    def add_grade(self) -> None:
        storage = self._require_storage()
        storage.add_grade(self)

    def delete_grade(self) -> None:
        storage = self._require_storage()
        storage.delete_grade(self.grade_id)

    def modify_grade(self, **updates: Any) -> 'Grade':
        storage = self._require_storage()
        return storage.update_grade(self.grade_id, updates)

    @classmethod
    def _require_storage(cls) -> 'StorageManager':
        if cls._storage is None:
            raise RuntimeError('Storage manager not bound to Grade model.')
        return cls._storage

    def __repr__(self) -> str:
        return f'Grade(grade_id={self.grade_id!r}, grade={self.grade!r}, marks_range={self.marks_range!r})'
