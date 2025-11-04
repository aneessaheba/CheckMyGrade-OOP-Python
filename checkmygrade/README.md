# CheckMyGrade

CheckMyGrade is a console application for managing students, courses, professors, and grade reports. It provides CSV-backed persistence, reversible password encryption, and a runtime toggle between Python list and linked list student collections.

## Features
- Student, course, and professor CRUD operations with uniqueness validation.
- CSV persistence with safe writes and immediate updates.
- Students can hold multiple course enrollments, each with dedicated grade and marks tracking.
- Every student receives an auto-generated ID, and the CLI lists students alphabetically by name.
- Students can view classmates for each enrolled course, complete with contact emails.
- Students and professors can view an alphabetised directory of professors with contact details and course descriptions.
- Search students by name, email, course, or grade with timing feedback.
- Sort students by name, average marks, or email while reporting elapsed time.
- Reports for students, courses, and professors plus aggregate statistics.
- Runtime switch between list and singly linked list storage for students.
- Simple XOR + Base64 password encryption (demo-only).

## Getting Started
```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
python main.py
```

The CLI prompts for login. Sample accounts are included in `data/login.csv`:

| User | Role | Password |
| ---- | ---- | -------- |
| `admin@example.edu` | admin | `adminpass` |
| `professor@example.edu` | professor | `profpass` |
| `student@example.edu` | student | `studpass` |

Passwords are stored encrypted; use the plaintext values when logging in.

### Switching Between List and Linked List
After logging in as an admin or professor, choose **"Switch student backend"** from the main menu. The active backend is displayed on every menu screen.

### CSV Schemas
- `data/students.csv`: `Student_id,Email_address,First_name,Last_name,Course_records` (each record encodes enrollments as `COURSE|GRADE|MARKS` segments separated by semicolons, for example `CS101|A|95;MATH201|B|88`)
- `data/courses.csv`: `Course_id,Course_name,Description,Credits`
- `data/professors.csv`: `Professor_id,Professor_name,Rank,Course_id,email_address`
- `data/login.csv`: `User_id,Password,Role`

### Running Tests
Tests use `unittest` and operate on temporary copies of the CSV files.
```bash
python -m unittest
```

### Seeding Large Student Datasets
Generate ≥1000 synthetic student records for performance testing:
```bash
python scripts/seed_large_students.py --count 1500
```

The script overwrites `data/students.csv` by default; pass `--output` to target another file. Tests import the same generator to create large fixtures safely.

## Security Notice
The XOR + Base64 approach in `services/security.py` is for demonstration only and **not** production-grade security. Use a proper password hashing library for real deployments.
