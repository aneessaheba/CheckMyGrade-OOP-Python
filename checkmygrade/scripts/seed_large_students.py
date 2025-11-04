from __future__ import annotations
import argparse
import csv
from pathlib import Path
from typing import Iterable, List
from config import COURSES_CSV, STUDENTS_CSV
from models.student import CourseEnrollment, serialize_enrollments
HEADERS = ['Student_id', 'Email_address', 'First_name', 'Last_name', 'Course_records']
DEFAULT_COUNT = 1200
GRADE_SEQUENCE = ['A', 'B', 'C', 'B', 'A', 'D', 'C', 'B']
FIRST_NAMES = ['Alex', 'Jordan', 'Taylor', 'Morgan', 'Riley', 'Casey', 'Robin', 'Skyler']
LAST_NAMES = ['Smith', 'Johnson', 'Rivera', 'Patel', 'Lee', 'Khan', 'Garcia', 'Nguyen']

def load_course_ids(course_csv: Path | None=None) -> List[str]:
    path = course_csv or COURSES_CSV
    if not path.exists():
        return ['CS101', 'MATH201', 'ENG150']
    with path.open(newline='', encoding='utf-8') as handle:
        reader = csv.DictReader(handle)
        courses = [row['Course_id'] for row in reader if row.get('Course_id')]
    return courses or ['CS101', 'MATH201', 'ENG150']

def generate_student_rows(count: int, course_ids: Iterable[str] | None=None, start_index: int=1) -> List[dict[str, str]]:
    courses = list(course_ids) if course_ids else load_course_ids(None)
    if not courses:
        courses = ['CS101']
    rows: List[dict[str, str]] = []
    if len(courses) >= 2:
        min_courses = 2
        max_courses = min(4, len(courses))
    else:
        min_courses = 1
        max_courses = 1
    span = max_courses - min_courses + 1
    for idx in range(count):
        student_number = start_index + idx
        student_id = f'STU{max(student_number, 1):04d}'
        first_name = FIRST_NAMES[idx % len(FIRST_NAMES)]
        last_name = LAST_NAMES[idx % len(LAST_NAMES)]
        email = f'{first_name.lower()}.{last_name.lower()}{idx}@example.edu'
        enrollment_count = min_courses if span <= 0 else min_courses + (idx % span)
        enrollments: List[CourseEnrollment] = []
        for offset in range(enrollment_count):
            course_id = courses[(idx + offset) % len(courses)]
            grade = GRADE_SEQUENCE[(idx + offset) % len(GRADE_SEQUENCE)]
            marks = 55 + (idx * 7 + offset * 3) % 46
            enrollments.append(CourseEnrollment(course_id, grade, marks))
        rows.append({'Student_id': student_id, 'Email_address': email, 'First_name': first_name, 'Last_name': last_name, 'Course_records': serialize_enrollments(enrollments)})
    return rows

def write_students_csv(path: Path, rows: Iterable[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADERS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Seed the students CSV with many records.')
    parser.add_argument('--count', type=int, default=DEFAULT_COUNT, help='Number of student rows to create')
    parser.add_argument('--output', type=Path, default=STUDENTS_CSV, help='Destination CSV file (defaults to data/students.csv)')
    parser.add_argument('--courses', type=Path, default=COURSES_CSV, help='Optional courses CSV to source course IDs from')
    return parser.parse_args()

def main() -> None:
    args = parse_args()
    course_ids = load_course_ids(args.courses)
    rows = generate_student_rows(args.count, course_ids)
    write_students_csv(args.output, rows)
    print(f'Wrote {len(rows)} student records to {args.output}')
if __name__ == '__main__':
    main()
