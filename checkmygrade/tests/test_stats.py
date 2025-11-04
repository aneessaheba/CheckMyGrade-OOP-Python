from __future__ import annotations
from models.student import CourseEnrollment, serialize_enrollments
from services import stats
from tests import CSVTestCase

class StatsTests(CSVTestCase):

    def setUp(self) -> None:
        super().setUp()
        rows = [
            {'Student_id': 'TST0001', 'Email_address': 'alice.cs101@example.edu', 'First_name': 'Alice', 'Last_name': 'Anderson', 'Course_records': serialize_enrollments([CourseEnrollment('CS101', 'A', 80), CourseEnrollment('MATH201', 'A', 90)])},
            {'Student_id': 'TST0002', 'Email_address': 'bob.cs101@example.edu', 'First_name': 'Bob', 'Last_name': 'Brown', 'Course_records': serialize_enrollments([CourseEnrollment('CS101', 'B', 70), CourseEnrollment('ECON200', 'B', 85)])},
            {'Student_id': 'TST0003', 'Email_address': 'carol.math@example.edu', 'First_name': 'Carol', 'Last_name': 'Clark', 'Course_records': serialize_enrollments([CourseEnrollment('MATH201', 'A', 100), CourseEnrollment('ENG150', 'A', 85)])}
        ]
        from scripts import seed_large_students
        seed_large_students.write_students_csv(self.students_csv, rows)
        self.storage = self.create_storage()

    def test_course_and_global_stats(self) -> None:
        course_stats = stats.calculate_course_stats(self.storage)
        self.assertAlmostEqual(course_stats['CS101']['average'], 75.0)
        self.assertAlmostEqual(course_stats['CS101']['median'], 75.0)
        self.assertAlmostEqual(course_stats['MATH201']['average'], 95.0)
        self.assertAlmostEqual(course_stats['MATH201']['median'], 95.0)
        global_stats = stats.calculate_global_stats(self.storage)
        self.assertAlmostEqual(global_stats['average'], 85.0)
        self.assertAlmostEqual(global_stats['median'], 85.0)
        table = stats.format_stats_table(course_stats, global_stats)
        self.assertIn('GLOBAL', table)
        self.assertIn('CS101', table)
