from __future__ import annotations
from models.course import Course
from services.storage import StorageError
from tests import CSVTestCase

class CourseStorageTests(CSVTestCase):

    def test_add_modify_delete_course(self) -> None:
        storage = self.create_storage()
        course = Course('BIO200', 'Intro Biology', 'Foundational biology course', 3)
        course.add_new_course()
        fetched = storage.get_course('BIO200')
        self.assertIsNotNone(fetched)
        course.modify_course(description='Updated syllabus', credits=4)
        updated = storage.get_course('BIO200')
        self.assertEqual(updated.credits, 4)
        self.assertIn('Updated syllabus', updated.description)
        storage.delete_course('BIO200')
        self.assertIsNone(storage.get_course('BIO200'))

    def test_duplicate_course_raises(self) -> None:
        storage = self.create_storage()
        course = Course('CS101', 'Computer Science', 'Existing', 4)
        with self.assertRaises(StorageError):
            storage.add_course(course)
