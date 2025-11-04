from __future__ import annotations
from scripts import seed_large_students
from services import search_sort
from tests import CSVTestCase

class SearchSortTests(CSVTestCase):

    def setUp(self) -> None:
        super().setUp()
        course_ids = seed_large_students.load_course_ids(self.courses_csv)
        rows = seed_large_students.generate_student_rows(1500, course_ids)
        seed_large_students.write_students_csv(self.students_csv, rows)
        self.storage = self.create_storage()

    def test_search_variants(self) -> None:
        results, elapsed = search_sort.search_students_by_name(self.storage, 'Alex')
        self.assertGreater(len(results), 0)
        print(f'search_students_by_name: {elapsed:.2f} ms for {len(results)} results')
        results, elapsed = search_sort.search_students_by_email(self.storage, 'alex.smith0@example.edu')
        self.assertEqual(len(results), 1)
        print(f'search_students_by_email: {elapsed:.2f} ms for {len(results)} results')
        first_student = self.storage.list_students()[0]
        self.assertTrue(first_student.enrollments)
        course_id = first_student.enrollments[0].course_id
        results, elapsed = search_sort.search_students_by_course(self.storage, course_id)
        self.assertGreater(len(results), 0)
        print(f'search_students_by_course: {elapsed:.2f} ms for {len(results)} results')
        grade = first_student.enrollments[0].grade
        results, elapsed = search_sort.search_students_by_grade(self.storage, grade)
        self.assertGreater(len(results), 0)
        print(f'search_students_by_grade: {elapsed:.2f} ms for {len(results)} results')

    def test_sorting_timings(self) -> None:
        asc_results, asc_time = search_sort.sort_students_by_marks(self.storage, descending=False)
        desc_results, desc_time = search_sort.sort_students_by_marks(self.storage, descending=True)
        self.assertGreaterEqual(len(asc_results), 2)
        def avg(student):
            marks = [en.marks for en in student.enrollments]
            return sum(marks) / len(marks) if marks else 0
        self.assertLessEqual(avg(asc_results[0]), avg(asc_results[1]))
        self.assertGreaterEqual(avg(desc_results[0]), avg(desc_results[1]))
        print(f'sort_students_by_marks ascending: {asc_time:.2f} ms')
        print(f'sort_students_by_marks descending: {desc_time:.2f} ms')
        asc_results, asc_time = search_sort.sort_students_by_email(self.storage, descending=False)
        desc_results, desc_time = search_sort.sort_students_by_email(self.storage, descending=True)
        self.assertTrue(asc_results[0].email_address <= asc_results[1].email_address)
        self.assertTrue(desc_results[0].email_address >= desc_results[1].email_address)
        print(f'sort_students_by_email ascending: {asc_time:.2f} ms')
        print(f'sort_students_by_email descending: {desc_time:.2f} ms')
