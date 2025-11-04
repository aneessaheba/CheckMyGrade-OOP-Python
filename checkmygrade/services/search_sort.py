from __future__ import annotations
from typing import Callable, List, Tuple
from models.student import Student
from services.storage import StorageManager
from services.timing import timed_call

def _timed(label: str, fn: Callable[[], List[Student]]) -> Tuple[List[Student], float]:
    return timed_call(label, fn)

def search_students_by_name(storage: StorageManager, substring: str) -> Tuple[List[Student], float]:
    query = substring.strip().lower()

    def op() -> List[Student]:
        return [student for student in storage.list_students() if query in student.first_name.lower() or query in student.last_name.lower()]
    return _timed('search_students_by_name', op)

def search_students_by_email(storage: StorageManager, email: str) -> Tuple[List[Student], float]:
    query = email.strip().lower()

    def op() -> List[Student]:
        student = storage.get_student(query)
        return [student] if student else []
    return _timed('search_students_by_email', op)

def search_students_by_course(storage: StorageManager, course_id: str) -> Tuple[List[Student], float]:
    cid = course_id.strip().upper()

    def op() -> List[Student]:
        return [student for student in storage.list_students() if cid in student.course_ids]
    return _timed('search_students_by_course', op)

def search_students_by_grade(storage: StorageManager, grade: str) -> Tuple[List[Student], float]:
    grade = grade.strip().upper()

    def op() -> List[Student]:
        return [student for student in storage.list_students() if any(enrollment.grade.upper() == grade for enrollment in student.enrollments)]
    return _timed('search_students_by_grade', op)

def sort_students_by_name(storage: StorageManager, descending: bool=False) -> Tuple[List[Student], float]:

    def op() -> List[Student]:
        return sorted(storage.list_students(), key=lambda s: (s.first_name.lower(), s.last_name.lower()), reverse=descending)
    return _timed('sort_students_by_name', op)

def sort_students_by_email(storage: StorageManager, descending: bool=False) -> Tuple[List[Student], float]:

    def op() -> List[Student]:
        return sorted(storage.list_students(), key=lambda s: s.email_address, reverse=descending)
    return _timed('sort_students_by_email', op)

def sort_students_by_marks(storage: StorageManager, descending: bool=False) -> Tuple[List[Student], float]:

    def average_marks(student: Student) -> float:
        if not student.enrollments:
            return 0.0
        return sum(enrollment.marks for enrollment in student.enrollments) / len(student.enrollments)

    def op() -> List[Student]:
        return sorted(storage.list_students(), key=average_marks, reverse=descending)
    return _timed('sort_students_by_marks', op)
