from __future__ import annotations
from collections import defaultdict
from statistics import mean
from typing import Iterable, Iterator, List, Tuple
from models.student import Student, CourseEnrollment
from services.storage import StorageManager

def _format_table(headers: Iterable[str], rows: Iterable[Iterable[str]]) -> str:
    headers = list(headers)
    rows = [list(row) for row in rows]
    widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(str(cell)))
    header_line = ' | '.join((h.ljust(widths[idx]) for idx, h in enumerate(headers)))
    separator = '-+-'.join(('-' * widths[idx] for idx in range(len(headers))))
    body_lines = [' | '.join((str(cell).ljust(widths[idx]) for idx, cell in enumerate(row))) for row in rows]
    return '\n'.join([header_line, separator, *body_lines]) if body_lines else header_line


def _iter_enrollments(storage: StorageManager) -> Iterator[Tuple[Student, CourseEnrollment]]:
    for student in storage.list_students():
        for enrollment in student.enrollments:
            yield student, enrollment


def _enrollment_summary(student: Student) -> str:
    if not student.enrollments:
        return '-'
    return ', '.join(f'{en.course_id}({en.grade}/{en.marks})' for en in student.enrollments)


def student_grade_report(storage: StorageManager) -> str:
    rows: List[List[str]] = []
    for student in sorted(storage.list_students(), key=lambda s: (s.last_name, s.first_name, s.email_address)):
        if not student.enrollments:
            rows.append([f'{student.first_name} {student.last_name}', student.student_id or '-', student.email_address, '-', '-', '-'])
            continue
        for enrollment in sorted(student.enrollments, key=lambda e: e.course_id):
            rows.append([
                f'{student.first_name} {student.last_name}',
                student.student_id or '-',
                student.email_address,
                enrollment.course_id,
                enrollment.grade,
                str(enrollment.marks),
            ])
    return _format_table(['Student', 'ID', 'Email', 'Course', 'Grade', 'Marks'], rows)


def course_grade_report(storage: StorageManager) -> str:
    course_marks: defaultdict[str, List[int]] = defaultdict(list)
    course_grades: defaultdict[str, set[str]] = defaultdict(set)
    course_students: defaultdict[str, set[str]] = defaultdict(set)
    for student, enrollment in _iter_enrollments(storage):
        course_marks[enrollment.course_id].append(enrollment.marks)
        course_grades[enrollment.course_id].add(enrollment.grade)
        course_students[enrollment.course_id].add(student.email_address)
    rows: List[List[str]] = []
    for course_id in sorted(course_marks.keys() | course_students.keys()):
        marks = course_marks.get(course_id, [])
        avg_marks = mean(marks) if marks else 0
        grades = ', '.join(sorted(course_grades.get(course_id, set()))) or '-'
        rows.append([
            course_id,
            str(len(course_students.get(course_id, set()))),
            f'{avg_marks:.2f}',
            grades,
        ])
    return _format_table(['Course', 'Students', 'Average Marks', 'Grades'], rows)


def professor_grade_report(storage: StorageManager) -> str:
    rows: List[List[str]] = []
    for professor in sorted(storage.list_professors(), key=lambda p: p.professor_name):
        marks = [enrollment.marks for student, enrollment in _iter_enrollments(storage) if enrollment.course_id == professor.course_id]
        avg_marks = mean(marks) if marks else 0
        rows.append([
            professor.professor_name,
            professor.email_address,
            professor.course_id,
            f'{avg_marks:.2f}',
        ])
    return _format_table(['Professor', 'Email', 'Course', 'Avg Marks'], rows)


def sorted_students_by_name(storage: StorageManager, descending: bool=False) -> str:
    students = sorted(storage.list_students(), key=lambda s: (s.first_name, s.last_name, s.email_address), reverse=descending)
    rows = ((s.student_id or '-', s.first_name, s.last_name, s.email_address, _enrollment_summary(s)) for s in students)
    return _format_table(['ID', 'First Name', 'Last Name', 'Email', 'Enrollments'], rows)


_GRADE_RANK = {grade: idx for idx, grade in enumerate(['A', 'B', 'C', 'D', 'E', 'F'])}


def _grade_key(entry: Tuple[Student, CourseEnrollment]) -> tuple[int, int, str, str]:
    student, enrollment = entry
    rank = _GRADE_RANK.get(enrollment.grade.upper(), len(_GRADE_RANK))
    return (rank, -enrollment.marks, student.last_name, student.first_name)


def sorted_students_by_grade(storage: StorageManager, descending: bool=False) -> str:
    entries = list(_iter_enrollments(storage))
    entries.sort(key=_grade_key, reverse=descending)
    rows = [
        [f'{student.first_name} {student.last_name}', student.student_id or '-', enrollment.course_id, enrollment.grade, str(enrollment.marks)]
        for student, enrollment in entries
    ]
    return _format_table(['Student', 'ID', 'Course', 'Grade', 'Marks'], rows)


def sorted_students_by_marks(storage: StorageManager, descending: bool=False) -> str:
    entries = list(_iter_enrollments(storage))
    entries.sort(key=lambda item: (item[1].marks, item[0].last_name, item[0].first_name), reverse=descending)
    rows = [
        [f'{student.first_name} {student.last_name}', student.student_id or '-', enrollment.course_id, str(enrollment.marks), enrollment.grade]
        for student, enrollment in entries
    ]
    return _format_table(['Student', 'ID', 'Course', 'Marks', 'Grade'], rows)
