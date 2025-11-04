from __future__ import annotations
from collections import OrderedDict
import csv
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Dict, Iterable, Iterator, List, Optional
from config import COURSES_CSV, LOGIN_CSV, PROFESSORS_CSV, STUDENTS_CSV, DEFAULT_STORAGE_BACKEND
from models.course import Course
from models.grade import Grade
from models.linked_list import LinkedList
from models.login_user import LoginUser
from models.professor import Professor
from models.student import Student, CourseEnrollment, parse_enrollments

class StorageError(Exception):
    pass
class StorageManager:

    def __init__(self, backend: Optional[str]=None) -> None:
        self.backend = (backend or DEFAULT_STORAGE_BACKEND).lower()
        self.student_collection: List[Student] | LinkedList[Student]
        self.students_index: Dict[str, Student] = {}
        self.student_id_index: Dict[str, Student] = {}
        self.courses: List[Course] = []
        self.courses_index: Dict[str, Course] = {}
        self.professors: List[Professor] = []
        self.professors_index: Dict[str, Professor] = {}
        self.login_users: List[LoginUser] = []
        self.login_index: Dict[str, LoginUser] = {}
        self.grades: Dict[str, Grade] = OrderedDict()
        self._student_id_counter: int = 0
        self._configure_backend()
        self._load_all()
        self._bind_models()

    def _configure_backend(self) -> None:
        if self.backend not in {'list', 'linked_list'}:
            self.backend = 'list'
        if self.backend == 'linked_list':
            self.student_collection = LinkedList()
        else:
            self.student_collection = []

    def switch_backend(self, backend: str) -> None:
        backend = backend.lower()
        if backend not in {'list', 'linked_list'}:
            raise ValueError("Backend must be 'list' or 'linked_list'.")
        if backend == self.backend:
            return
        students = list(self.iter_students())
        self.backend = backend
        if backend == 'linked_list':
            self.student_collection = LinkedList(students)
        else:
            self.student_collection = list(students)

    def backend_label(self) -> str:
        return self.backend.replace('_', ' ').title()

    def _bind_models(self) -> None:
        Student.bind_storage(self)
        Course.bind_storage(self)
        Professor.bind_storage(self)
        Grade.bind_storage(self)
        LoginUser.bind_storage(self)

    def _load_all(self) -> None:
        self._load_students(STUDENTS_CSV)
        self._load_courses(COURSES_CSV)
        self._load_professors(PROFESSORS_CSV)
        self._load_login(LOGIN_CSV)

    def _load_students(self, path: Path) -> None:
        rows = self._read_csv(path)
        students = [Student.from_dict(row) for row in rows]
        self.students_index.clear()
        self.student_id_index = {}
        max_number = 0

        def ensure_id(student: Student) -> None:
            nonlocal max_number
            if student.student_id:
                number = self._extract_student_number(student.student_id)
                if number is None:
                    max_number += 1
                    student.student_id = self._format_student_id(max_number)
                else:
                    max_number = max(max_number, number)
                    student.student_id = self._format_student_id(number)
            else:
                max_number += 1
                student.student_id = self._format_student_id(max_number)

        prepared: List[Student] = []
        for student in students:
            ensure_id(student)
            prepared.append(student)
            self.students_index[student.email_address] = student
            if student.student_id:
                self.student_id_index[student.student_id] = student

        if isinstance(self.student_collection, LinkedList):
            self.student_collection.clear()
            for student in prepared:
                self.student_collection.append(student)
        else:
            self.student_collection.clear()
            self.student_collection.extend(prepared)

        self._student_id_counter = max_number

    def _load_courses(self, path: Path) -> None:
        rows = self._read_csv(path)
        self.courses = [Course.from_dict(row) for row in rows]
        self.courses_index = {course.course_id: course for course in self.courses}

    def _load_professors(self, path: Path) -> None:
        rows = self._read_csv(path)
        self.professors = [Professor.from_dict(row) for row in rows]
        self.professors_index = {prof.professor_id: prof for prof in self.professors}

    def _load_login(self, path: Path) -> None:
        rows = self._read_csv(path)
        self.login_users = [LoginUser.from_dict(row) for row in rows]
        self.login_index = {user.email_id: user for user in self.login_users}

    def iter_students(self) -> Iterator[Student]:
        if isinstance(self.student_collection, LinkedList):
            yield from self.student_collection
        else:
            yield from self.student_collection

    def list_students(self) -> List[Student]:
        return sorted(self.iter_students(), key=lambda s: (s.last_name.lower(), s.first_name.lower(), s.email_address))

    def get_student(self, email_address: str) -> Optional[Student]:
        return self.students_index.get(email_address.strip().lower())

    def get_student_by_id(self, student_id: str) -> Optional[Student]:
        return self.student_id_index.get(student_id.strip())

    def students_by_course(self, course_id: str) -> List[Student]:
        cid = course_id.strip().upper()
        return [student for student in self.list_students() if cid in student.course_ids]

    def classmates_for_course(self, course_id: str, exclude_email: Optional[str] = None) -> List[Student]:
        classmates = self.students_by_course(course_id)
        if exclude_email:
            email = exclude_email.strip().lower()
            classmates = [student for student in classmates if student.email_address != email]
        return classmates

    def professor_by_course(self, course_id: str) -> Optional[Professor]:
        cid = course_id.strip().upper()
        for professor in self.professors:
            if professor.course_id == cid:
                return professor
        return None

    def students_by_professor(self, professor_id: str) -> List[Student]:
        pid = professor_id.strip().lower()
        professor = self.professors_index.get(pid)
        if not professor:
            return []
        return self.students_by_course(professor.course_id)

    def add_student(self, student: Student) -> Student:
        email = student.email_address
        if not email:
            raise StorageError('Student email address cannot be empty.')
        if not student.enrollments:
            raise StorageError('Student must be enrolled in at least one course.')
        if email in self.students_index:
            raise StorageError(f'Student with email {email} already exists.')
        if student.student_id:
            number = self._extract_student_number(student.student_id)
            if number is None:
                student.student_id = self._generate_student_id()
            else:
                formatted = self._format_student_id(number)
                if formatted in self.student_id_index:
                    raise StorageError(f'Student ID {formatted} already exists.')
                student.student_id = formatted
                self._student_id_counter = max(self._student_id_counter, number)
        else:
            student.student_id = self._generate_student_id()
        if isinstance(self.student_collection, LinkedList):
            self.student_collection.append(student)
        else:
            self.student_collection.append(student)
        self.students_index[email] = student
        if student.student_id:
            self.student_id_index[student.student_id] = student
        self._persist_students()
        return student

    def delete_student(self, email_address: str) -> None:
        email = email_address.strip().lower()
        student = self.students_index.get(email)
        if student is None:
            raise StorageError(f'Student with email {email} not found.')
        if isinstance(self.student_collection, LinkedList):
            removed = self.student_collection.delete(lambda s: s.email_address == email)
            if not removed:
                raise StorageError(f'Failed to remove student {email} from linked list.')
        else:
            self.student_collection[:] = [s for s in self.student_collection if s.email_address != email]
        del self.students_index[email]
        if student.student_id:
            self.student_id_index.pop(student.student_id, None)
        self._persist_students()

    def update_student(self, email_address: str, updates: Dict[str, object]) -> Student:
        email = email_address.strip().lower()
        student = self.students_index.get(email)
        if student is None:
            raise StorageError(f'Student with email {email} not found.')
        for key, value in updates.items():
            if key == 'email_address' and value != email:
                new_email = str(value).strip().lower()
                if not new_email:
                    raise StorageError('Email address cannot be empty.')
                if new_email != email and new_email in self.students_index:
                    raise StorageError('Another student already uses that email.')
                del self.students_index[email]
                student.email_address = new_email
                self.students_index[new_email] = student
                email = new_email
            elif key == 'enrollments':
                new_enrollments = self._coerce_enrollments(value)
                if not new_enrollments:
                    raise StorageError('Student must be enrolled in at least one course.')
                student.enrollments = new_enrollments
            elif key == 'student_id':
                raise StorageError('Student ID cannot be modified.')
            elif hasattr(student, key):
                setattr(student, key, value)
        self._persist_students()
        return student

    def _coerce_enrollments(self, value: object) -> List[CourseEnrollment]:
        if isinstance(value, str):
            return parse_enrollments(value)
        enrollments: List[CourseEnrollment] = []
        if isinstance(value, list):
            for item in value:
                if isinstance(item, CourseEnrollment):
                    enrollments.append(item)
                elif isinstance(item, dict):
                    enrollments.append(CourseEnrollment(**item))
                else:
                    raise StorageError('Invalid enrollment payload.')
            return enrollments
        raise StorageError('Enrollments must be provided as list or encoded string.')

    def _persist_students(self) -> None:
        students = [s.to_dict() for s in self.list_students()]
        headers = ['Student_id', 'Email_address', 'First_name', 'Last_name', 'Course_records']
        self._write_csv(STUDENTS_CSV, headers, students)

    def _generate_student_id(self) -> str:
        self._student_id_counter += 1
        return self._format_student_id(self._student_id_counter)

    @staticmethod
    def _format_student_id(number: int) -> str:
        return f'STU{max(number, 1):04d}'

    @staticmethod
    def _extract_student_number(student_id: str) -> Optional[int]:
        if not student_id:
            return None
        digits = ''.join(ch for ch in str(student_id) if ch.isdigit())
        return int(digits) if digits else None

    def list_courses(self) -> List[Course]:
        return list(self.courses)

    def get_course(self, course_id: str) -> Optional[Course]:
        return self.courses_index.get(course_id.strip().upper())

    def add_course(self, course: Course) -> Course:
        cid = course.course_id
        if not cid:
            raise StorageError('Course ID cannot be empty.')
        if cid in self.courses_index:
            raise StorageError(f'Course with id {cid} already exists.')
        self.courses.append(course)
        self.courses_index[cid] = course
        self._persist_courses()
        return course

    def update_course(self, course_id: str, updates: Dict[str, object]) -> Course:
        cid = course_id.strip().upper()
        course = self.courses_index.get(cid)
        if not course:
            raise StorageError(f'Course {cid} not found.')
        for key, value in updates.items():
            if key == 'course_id':
                new_cid = str(value).strip().upper()
                if not new_cid:
                    raise StorageError('Course ID cannot be empty.')
                if new_cid != cid and new_cid in self.courses_index:
                    raise StorageError('Another course already uses that ID.')
                del self.courses_index[cid]
                course.course_id = new_cid
                self.courses_index[new_cid] = course
                cid = new_cid
            elif hasattr(course, key):
                setattr(course, key, value)
        self._persist_courses()
        return course

    def delete_course(self, course_id: str) -> None:
        cid = course_id.strip().upper()
        if cid not in self.courses_index:
            raise StorageError(f'Course {cid} not found.')
        self.courses = [course for course in self.courses if course.course_id != cid]
        del self.courses_index[cid]
        self._persist_courses()

    def _persist_courses(self) -> None:
        headers = ['Course_id', 'Course_name', 'Description', 'Credits']
        self._write_csv(COURSES_CSV, headers, [c.to_dict() for c in self.courses])

    def list_professors(self) -> List[Professor]:
        return sorted(self.professors, key=lambda p: p.professor_name)

    def get_professor(self, professor_id: str) -> Optional[Professor]:
        return self.professors_index.get(professor_id.strip().lower())

    def add_professor(self, professor: Professor) -> Professor:
        pid = professor.professor_id
        if not pid:
            raise StorageError('Professor ID cannot be empty.')
        if pid in self.professors_index:
            raise StorageError(f'Professor with id {pid} already exists.')
        self.professors.append(professor)
        self.professors_index[pid] = professor
        self._persist_professors()
        return professor

    def update_professor(self, professor_id: str, updates: Dict[str, object]) -> Professor:
        pid = professor_id.strip().lower()
        professor = self.professors_index.get(pid)
        if not professor:
            raise StorageError(f'Professor {pid} not found.')
        for key, value in updates.items():
            if key == 'professor_id':
                new_pid = str(value).strip().lower()
                if not new_pid:
                    raise StorageError('Professor ID cannot be empty.')
                if new_pid != pid and new_pid in self.professors_index:
                    raise StorageError('Another professor already uses that ID.')
                del self.professors_index[pid]
                professor.professor_id = new_pid
                professor.email_address = new_pid
                self.professors_index[new_pid] = professor
                pid = new_pid
            elif hasattr(professor, key):
                setattr(professor, key, value)
        self._persist_professors()
        return professor

    def delete_professor(self, professor_id: str) -> None:
        pid = professor_id.strip().lower()
        if pid not in self.professors_index:
            raise StorageError(f'Professor {pid} not found.')
        self.professors = [p for p in self.professors if p.professor_id != pid]
        del self.professors_index[pid]
        self._persist_professors()

    def _persist_professors(self) -> None:
        headers = ['Professor_id', 'Professor_name', 'Rank', 'Course_id', 'email_address']
        self._write_csv(PROFESSORS_CSV, headers, [p.to_dict() for p in self.professors])

    def list_grades(self) -> List[Grade]:
        return list(self.grades.values())

    def add_grade(self, grade: Grade) -> Grade:
        gid = grade.grade_id
        if gid in self.grades:
            raise StorageError(f'Grade {gid} already exists.')
        self.grades[gid] = grade
        return grade

    def update_grade(self, grade_id: str, updates: Dict[str, object]) -> Grade:
        gid = grade_id.strip().upper()
        grade = self.grades.get(gid)
        if not grade:
            raise StorageError(f'Grade {gid} not found.')
        for key, value in updates.items():
            if hasattr(grade, key):
                setattr(grade, key, value)
        if grade.grade_id != gid:
            self.grades.pop(gid)
            self.grades[grade.grade_id] = grade
        return grade

    def delete_grade(self, grade_id: str) -> None:
        gid = grade_id.strip().upper()
        if gid not in self.grades:
            raise StorageError(f'Grade {gid} not found.')
        del self.grades[gid]

    def list_login_users(self) -> List[LoginUser]:
        return list(self.login_users)

    def authenticate_user(self, email: str, password: str) -> Optional[LoginUser]:
        user = self.login_index.get(email.strip().lower())
        if not user:
            return None
        return user if user.login(password) else None

    def update_login_user(self, email: str, updates: Dict[str, object]) -> LoginUser:
        uid = email.strip().lower()
        user = self.login_index.get(uid)
        if not user:
            raise StorageError(f'Login user {uid} not found.')
        for key, value in updates.items():
            if key == 'password':
                user.password = str(value)
            elif key == 'role':
                user.role = str(value)
            elif key == 'email_id':
                new_uid = str(value).strip().lower()
                if not new_uid:
                    raise StorageError('User ID cannot be empty.')
                if new_uid != uid and new_uid in self.login_index:
                    raise StorageError('Login ID already exists.')
                del self.login_index[uid]
                user.email_id = new_uid
                self.login_index[new_uid] = user
                uid = new_uid
        self._persist_login()
        return user

    def add_login_user(self, user: LoginUser) -> LoginUser:
        uid = user.email_id
        if uid in self.login_index:
            raise StorageError(f'Login user {uid} already exists.')
        self.login_users.append(user)
        self.login_index[uid] = user
        self._persist_login()
        return user

    def delete_login_user(self, email: str) -> None:
        uid = email.strip().lower()
        if uid not in self.login_index:
            raise StorageError(f'Login user {uid} not found.')
        self.login_users = [user for user in self.login_users if user.email_id != uid]
        del self.login_index[uid]
        self._persist_login()

    def _persist_login(self) -> None:
        headers = ['User_id', 'Password', 'Role']
        self._write_csv(LOGIN_CSV, headers, [u.to_dict() for u in self.login_users])

    @staticmethod
    def _read_csv(path: Path) -> List[Dict[str, str]]:
        if not path.exists():
            return []
        with path.open(newline='', encoding='utf-8') as handle:
            reader = csv.DictReader(handle)
            return [dict(row) for row in reader]

    @staticmethod
    def _write_csv(path: Path, headers: Iterable[str], rows: Iterable[Dict[str, str]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_file = NamedTemporaryFile('w', delete=False, newline='', encoding='utf-8')
        try:
            with temp_file as handle:
                writer = csv.DictWriter(handle, fieldnames=list(headers))
                writer.writeheader()
                for row in rows:
                    writer.writerow(row)
            shutil.move(temp_file.name, path)
        except Exception as exc:
            try:
                Path(temp_file.name).unlink(missing_ok=True)
            finally:
                raise StorageError(f'Failed to write CSV {path}: {exc}')
