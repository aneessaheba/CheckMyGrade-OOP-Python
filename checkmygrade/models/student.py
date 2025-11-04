from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, ClassVar, Dict, Iterable, List, Optional, TYPE_CHECKING
if TYPE_CHECKING:
    from services.storage import StorageManager

ENTRY_SEPARATOR = ';'
FIELD_SEPARATOR = '|'


def parse_enrollments(raw: str) -> List['CourseEnrollment']:
    enrollments: List['CourseEnrollment'] = []
    for token in filter(None, (piece.strip() for piece in raw.split(ENTRY_SEPARATOR))):
        enrollments.append(CourseEnrollment.from_token(token))
    return enrollments


def serialize_enrollments(items: Iterable['CourseEnrollment']) -> str:
    return ENTRY_SEPARATOR.join(item.to_token() for item in items)


@dataclass(slots=True)
class CourseEnrollment:
    course_id: str
    grade: str
    marks: int

    def __post_init__(self) -> None:
        self.course_id = self.course_id.strip().upper()
        self.grade = self.grade.strip().upper()
        if isinstance(self.marks, str):
            self.marks = int(self.marks)

    def to_token(self) -> str:
        return FIELD_SEPARATOR.join((self.course_id, self.grade, str(self.marks)))

    @staticmethod
    def from_token(token: str) -> 'CourseEnrollment':
        parts = [part.strip() for part in token.split(FIELD_SEPARATOR)]
        if len(parts) != 3:
            raise ValueError(f'Invalid enrollment token: {token!r}')
        course_id, grade, marks = parts
        return CourseEnrollment(course_id=course_id, grade=grade, marks=int(marks))


@dataclass(slots=True)
class Student:
    first_name: str
    last_name: str
    email_address: str
    enrollments: List[CourseEnrollment] = field(default_factory=list)
    student_id: Optional[str] = None
    _storage: ClassVar['StorageManager' | None] = None

    def __post_init__(self) -> None:
        self.email_address = self.email_address.strip().lower()
        self.first_name = self.first_name.strip().title()
        self.last_name = self.last_name.strip().title()
        if self.student_id is not None:
            self.student_id = str(self.student_id).strip()
        for enrollment in self.enrollments:
            if isinstance(enrollment.marks, str):
                enrollment.marks = int(enrollment.marks)

    @property
    def course_ids(self) -> List[str]:
        return [en.course_id for en in self.enrollments]

    @property
    def grades(self) -> Dict[str, str]:
        return {en.course_id: en.grade for en in self.enrollments}

    @property
    def marks(self) -> Dict[str, int]:
        return {en.course_id: en.marks for en in self.enrollments}

    @property
    def primary_enrollment(self) -> Optional[CourseEnrollment]:
        return self.enrollments[0] if self.enrollments else None

    @classmethod
    def bind_storage(cls, storage: 'StorageManager') -> None:
        cls._storage = storage

    @staticmethod
    def from_dict(payload: Dict[str, str]) -> 'Student':
        enrollments = parse_enrollments(payload.get('Course_records', ''))
        return Student(first_name=payload['First_name'], last_name=payload['Last_name'], email_address=payload['Email_address'], enrollments=enrollments, student_id=payload.get('Student_id'))

    def to_dict(self) -> Dict[str, str]:
        return {'Student_id': self.student_id or '', 'First_name': self.first_name, 'Last_name': self.last_name, 'Email_address': self.email_address, 'Course_records': serialize_enrollments(self.enrollments)}

    def display_records(self) -> str:
        lines = [f'{self.first_name} {self.last_name} ({self.email_address})', f'ID: {self.student_id or "-"}']
        if not self.enrollments:
            lines.append('No courses enrolled.')
        else:
            lines.append('Courses:')
            for enrollment in sorted(self.enrollments, key=lambda e: e.course_id):
                lines.append(f' - {enrollment.course_id}: Grade {enrollment.grade}, Marks {enrollment.marks}')
        return '\n'.join(lines)

    def add_new_student(self) -> None:
        storage = self._require_storage()
        storage.add_student(self)

    def delete_student(self) -> None:
        storage = self._require_storage()
        storage.delete_student(self.email_address)

    def update_student_record(self, **updates: Any) -> 'Student':
        storage = self._require_storage()
        return storage.update_student(self.email_address, updates)

    def check_my_grades(self) -> Dict[str, str]:
        return self.grades

    def check_my_marks(self) -> Dict[str, int]:
        return self.marks

    @classmethod
    def _require_storage(cls) -> 'StorageManager':
        if cls._storage is None:
            raise RuntimeError('Storage manager not bound to Student model.')
        return cls._storage

    def __repr__(self) -> str:
        return f'Student(student_id={self.student_id!r}, email_address={self.email_address!r}, first_name={self.first_name!r}, last_name={self.last_name!r}, courses={self.course_ids!r})'
