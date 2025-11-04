from __future__ import annotations
from models.professor import Professor
from tests import CSVTestCase

class ProfessorStorageTests(CSVTestCase):

    def test_add_modify_delete_professor(self) -> None:
        storage = self.create_storage()
        professor = Professor(professor_id='dr.mills@example.edu', professor_name='Dr Mills', rank='Associate', course_id='CS101', email_address='dr.mills@example.edu')
        professor.add_new_professor()
        fetched = storage.get_professor('dr.mills@example.edu')
        self.assertIsNotNone(fetched)
        professor.modify_professor_details(rank='Full', course_id='MATH201')
        updated = storage.get_professor('dr.mills@example.edu')
        self.assertEqual(updated.rank, 'Full')
        self.assertEqual(updated.course_id, 'MATH201')
        storage.delete_professor('dr.mills@example.edu')
        self.assertIsNone(storage.get_professor('dr.mills@example.edu'))

    def test_show_course_details(self) -> None:
        storage = self.create_storage()
        professor = storage.list_professors()[0]
        course = professor.show_course_details_by_professor()
        if course:
            self.assertEqual(course.course_id, professor.course_id)
        else:
            self.fail('Professor should have an associated course')

    def test_professor_roster(self) -> None:
        storage = self.create_storage()
        professor = storage.list_professors()[0]
        roster = storage.students_by_course(professor.course_id)
        self.assertGreater(len(roster), 0)
        match = storage.professor_by_course(professor.course_id)
        self.assertIsNotNone(match)
        if match:
            self.assertEqual(match.professor_id, professor.professor_id)
        self.assertEqual(len(professor.list_students()), len(roster))
