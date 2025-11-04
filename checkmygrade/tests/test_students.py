from __future__ import annotations
from models.student import Student, CourseEnrollment
from scripts import seed_large_students
from services.storage import StorageError
from tests import CSVTestCase

class StudentStorageTests(CSVTestCase):

    def setUp(self) -> None:
        super().setUp()
        course_ids = seed_large_students.load_course_ids(self.courses_csv)
        rows = seed_large_students.generate_student_rows(1200, course_ids)
        seed_large_students.write_students_csv(self.students_csv, rows)

    def test_add_update_delete_student(self) -> None:
        storage = self.create_storage()
        self.assertGreaterEqual(len(storage.list_students()), 1000)
        student = Student(first_name='Jamie', last_name='Doe', email_address='jamie.doe@example.edu', enrollments=[CourseEnrollment('CS101', 'B', 78), CourseEnrollment('ENG150', 'A', 88)])
        student.add_new_student()
        self.assertIsNotNone(storage.get_student(student.email_address))
        self.assertTrue(student.student_id)
        updated_enrollments = [CourseEnrollment('CS101', 'A', 91), CourseEnrollment('ENG150', 'A', 90)]
        updated = student.update_student_record(enrollments=updated_enrollments)
        self.assertEqual(updated.student_id, student.student_id)
        self.assertEqual(updated.grades['CS101'], 'A')
        self.assertEqual(updated.marks['CS101'], 91)
        storage.delete_student(student.email_address)
        self.assertIsNone(storage.get_student(student.email_address))
        refreshed = self.create_storage()
        self.assertIsNone(refreshed.get_student(student.email_address))

    def test_duplicate_student_raises(self) -> None:
        storage = self.create_storage()
        student = Student(first_name='Alex', last_name='Smith', email_address='existing.student@example.edu', enrollments=[CourseEnrollment('CS101', 'B', 85), CourseEnrollment('MATH201', 'A', 93)])
        student.add_new_student()
        with self.assertRaises(StorageError):
            storage.add_student(student)
