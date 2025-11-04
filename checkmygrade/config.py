from __future__ import annotations
import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'data'
DEFAULT_SECRET_KEY = 'checkmygrade-secret-key'
SECRET_KEY = os.environ.get('CHECKMYGRADE_SECRET_KEY', DEFAULT_SECRET_KEY)
DEFAULT_STORAGE_BACKEND = os.environ.get('CHECKMYGRADE_STORAGE', 'list')
STUDENTS_CSV = DATA_DIR / 'students.csv'
COURSES_CSV = DATA_DIR / 'courses.csv'
PROFESSORS_CSV = DATA_DIR / 'professors.csv'
LOGIN_CSV = DATA_DIR / 'login.csv'
