from __future__ import annotations
import shutil
import tempfile
import unittest
from pathlib import Path
import services.storage as storage_module

class CSVTestCase(unittest.TestCase):
    data_files = ['students.csv', 'courses.csv', 'professors.csv', 'login.csv']

    def setUp(self) -> None:
        super().setUp()
        self._temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self._temp_dir.name)
        self.project_root = Path(__file__).resolve().parent.parent
        self.data_root = self.project_root / 'data'
        for filename in self.data_files:
            source = self.data_root / filename
            target = self.temp_path / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        self._patch_storage_paths()

    def tearDown(self) -> None:
        self._restore_storage_paths()
        self._temp_dir.cleanup()
        super().tearDown()

    @property
    def students_csv(self) -> Path:
        return self.temp_path / 'students.csv'

    @property
    def courses_csv(self) -> Path:
        return self.temp_path / 'courses.csv'

    @property
    def professors_csv(self) -> Path:
        return self.temp_path / 'professors.csv'

    @property
    def login_csv(self) -> Path:
        return self.temp_path / 'login.csv'

    def _patch_storage_paths(self) -> None:
        self._original_paths = {'STUDENTS_CSV': storage_module.STUDENTS_CSV, 'COURSES_CSV': storage_module.COURSES_CSV, 'PROFESSORS_CSV': storage_module.PROFESSORS_CSV, 'LOGIN_CSV': storage_module.LOGIN_CSV}
        storage_module.STUDENTS_CSV = self.students_csv
        storage_module.COURSES_CSV = self.courses_csv
        storage_module.PROFESSORS_CSV = self.professors_csv
        storage_module.LOGIN_CSV = self.login_csv

    def _restore_storage_paths(self) -> None:
        for key, value in self._original_paths.items():
            setattr(storage_module, key, value)

    def create_storage(self, backend: str='list') -> storage_module.StorageManager:
        return storage_module.StorageManager(backend=backend)
