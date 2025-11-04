from __future__ import annotations
from getpass import getpass
from typing import Dict, Iterable, List, Optional
from models.course import Course
from models.login_user import LoginUser
from models.professor import Professor
from models.student import Student, CourseEnrollment
from services import reports, search_sort, stats
from services.storage import StorageError, StorageManager

class CheckMyGradeApp:

    def __init__(self) -> None:
        self.storage = StorageManager()
        self.current_user: Optional[LoginUser] = None

    def run(self) -> None:
        print('Welcome to CheckMyGrade')
        try:
            while True:
                self._print_backend_banner()
                print('1) Login')
                print('2) Exit')
                choice = input('Select an option: ').strip()
                if choice == '1':
                    self._handle_login()
                elif choice == '2':
                    print('Goodbye!')
                    return
                else:
                    print('Invalid selection. Please try again.\n')
        except KeyboardInterrupt:
            print('\nSession terminated.')

    def _print_backend_banner(self) -> None:
        print(f'\nActive student collection: {self.storage.backend_label()}\n')

    def _handle_login(self) -> None:
        email = input('Email: ').strip().lower()
        password = getpass('Password: ')
        user = self.storage.authenticate_user(email, password)
        if not user:
            print('Invalid credentials.\n')
            return
        self.current_user = user
        print(f'Welcome, {user.email_id}! Role: {user.role}\n')
        if user.role in {'admin', 'professor'}:
            self._admin_menu()
        elif user.role == 'student':
            self._student_menu()
        else:
            print('Role not recognized; logging out.\n')
        self.current_user = None

    def _admin_menu(self) -> None:
        while True:
            print('--- Admin/Professor Menu ---')
            print('1) Manage students')
            print('2) Manage courses')
            print('3) Manage professors')
            print('4) Reports')
            print('5) Statistics')
            print('6) Switch student backend')
            print('7) Change password')
            print('8) Logout')
            choice = input('Choose an option: ').strip()
            if choice == '1':
                self._students_menu()
            elif choice == '2':
                self._courses_menu()
            elif choice == '3':
                self._professors_menu()
            elif choice == '4':
                self._reports_menu()
            elif choice == '5':
                self._stats_menu()
            elif choice == '6':
                self._switch_backend()
            elif choice == '7':
                self._change_password()
            elif choice == '8':
                print('Logged out.\n')
                return
            else:
                print('Invalid option.\n')

    def _student_menu(self) -> None:
        if not self.current_user:
            return
        while True:
            print('--- Student Menu ---')
            print('1) View my record')
            print('2) View my grade')
            print('3) View my marks')
            print('4) View my course details')
            print('5) View my professor')
            print('6) View professor directory')
            print('7) View my classmates')
            print('8) Change password')
            print('9) Logout')
            choice = input('Choose an option: ').strip()
            if choice == '1':
                student = self.storage.get_student(self.current_user.email_id)
                if student:
                    print(self._format_student_table([student]))
                else:
                    print('Record not found.\n')
            elif choice == '2':
                student = self.storage.get_student(self.current_user.email_id)
                if student:
                    print(self._format_grades_table(student.check_my_grades()))
                    print()
                else:
                    print('Record not found.\n')
            elif choice == '3':
                student = self.storage.get_student(self.current_user.email_id)
                if student:
                    print(self._format_marks_table(student.check_my_marks()))
                    print()
                else:
                    print('Record not found.\n')
            elif choice == '4':
                self._view_student_course_details()
            elif choice == '5':
                self._view_student_professor()
            elif choice == '6':
                self._show_professor_directory()
            elif choice == '7':
                self._view_student_classmates()
            elif choice == '8':
                self._change_password()
            elif choice == '9':
                print('Logged out.\n')
                return
            else:
                print('Invalid option.\n')

    def _view_student_course_details(self) -> None:
        student = self.storage.get_student(self.current_user.email_id)
        if not student:
            print('Record not found.\n')
            return
        print(self._format_course_details_table(student))
        print()

    def _view_student_professor(self) -> None:
        student = self.storage.get_student(self.current_user.email_id)
        if not student:
            print('Record not found.\n')
            return
        print(self._format_student_professors_table(student))
        print()

    def _view_student_classmates(self) -> None:
        student = self.storage.get_student(self.current_user.email_id)
        if not student:
            print('Record not found.\n')
            return
        rows: List[List[str]] = []
        for enrollment in sorted(student.enrollments, key=lambda e: e.course_id):
            classmates = self.storage.classmates_for_course(enrollment.course_id, student.email_address)
            classmates.sort(key=lambda mate: (mate.last_name.lower(), mate.first_name.lower(), mate.email_address))
            for mate in classmates:
                rows.append([enrollment.course_id, mate.first_name, mate.last_name, mate.email_address])
        print(self._render_table(['Course', 'First Name', 'Last Name', 'Email'], rows))
        print()

    def _students_menu(self) -> None:
        while True:
            print('\n--- Student Management ---')
            print('1) List students')
            print('2) Add student')
            print('3) Delete student')
            print('4) Modify student')
            print('5) Search students')
            print('6) Sort students')
            print('7) Back')
            choice = input('Choose an option: ').strip()
            if choice == '1':
                students = self.storage.list_students()
                print(self._format_student_table(students))
            elif choice == '2':
                self._add_student()
            elif choice == '3':
                self._delete_student()
            elif choice == '4':
                self._modify_student()
            elif choice == '5':
                self._search_students()
            elif choice == '6':
                self._sort_students()
            elif choice == '7':
                return
            else:
                print('Invalid option.\n')

    def _add_student(self) -> None:
        print('\nAdd new student')
        first_name = self._prompt_required('First name: ')
        last_name = self._prompt_required('Last name: ')
        email = self._prompt_required('Email: ').lower()
        enrollments = self._collect_enrollments()
        student = Student(first_name, last_name, email, enrollments)
        try:
            student.add_new_student()
            print(f'Student added successfully with ID {student.student_id}.\n')
        except StorageError as exc:
            print(f'Error: {exc}\n')

    def _delete_student(self) -> None:
        email = self._prompt_required('Email of student to delete: ')
        try:
            self.storage.delete_student(email)
            print('Student deleted.\n')
        except StorageError as exc:
            print(f'Error: {exc}\n')

    def _modify_student(self) -> None:
        email = self._prompt_required('Email of student to modify: ')
        student = self.storage.get_student(email)
        if not student:
            print('Student not found.\n')
            return
        print('Press Enter to keep current values.')
        first_name = input(f'First name [{student.first_name}]: ') or student.first_name
        last_name = input(f'Last name [{student.last_name}]: ') or student.last_name
        new_email = input(f'Email [{student.email_address}]: ').strip()
        updates: Dict[str, object] = {'first_name': first_name, 'last_name': last_name}
        if new_email:
            updates['email_address'] = new_email
        print('Current enrollments:')
        print(self._format_enrollment_summary(student))
        update_courses = input('Update enrollments? (y/N): ').strip().lower() == 'y'
        if update_courses:
            updates['enrollments'] = self._collect_enrollments(student.enrollments)
        try:
            updated = student.update_student_record(**updates)
            print('Updated record:')
            print(updated.display_records())
            print()
        except (StorageError, ValueError) as exc:
            print(f'Error: {exc}\n')

    def _search_students(self) -> None:
        print('\nSearch Students')
        print('1) By name')
        print('2) By email')
        print('3) By course')
        print('4) By grade')
        choice = input('Choose search type: ').strip()
        if choice == '1':
            query = self._prompt_required('Name contains: ')
            results, elapsed = search_sort.search_students_by_name(self.storage, query)
        elif choice == '2':
            query = self._prompt_required('Email: ')
            results, elapsed = search_sort.search_students_by_email(self.storage, query)
        elif choice == '3':
            query = self._prompt_required('Course ID: ')
            results, elapsed = search_sort.search_students_by_course(self.storage, query)
        elif choice == '4':
            query = self._prompt_required('Grade: ')
            results, elapsed = search_sort.search_students_by_grade(self.storage, query)
        else:
            print('Invalid option.\n')
            return
        print(self._format_student_table(results))
        print(f'Operation completed in {elapsed:.2f} ms.\n')

    def _sort_students(self) -> None:
        print('\nSort Students')
        print('1) By name (ascending)')
        print('2) By name (descending)')
        print('3) By marks (ascending)')
        print('4) By marks (descending)')
        print('5) By email (ascending)')
        print('6) By email (descending)')
        choice = input('Choose sort type: ').strip()
        if choice == '1':
            results, elapsed = search_sort.sort_students_by_name(self.storage, descending=False)
        elif choice == '2':
            results, elapsed = search_sort.sort_students_by_name(self.storage, descending=True)
        elif choice == '3':
            results, elapsed = search_sort.sort_students_by_marks(self.storage, descending=False)
        elif choice == '4':
            results, elapsed = search_sort.sort_students_by_marks(self.storage, descending=True)
        elif choice == '5':
            results, elapsed = search_sort.sort_students_by_email(self.storage, descending=False)
        elif choice == '6':
            results, elapsed = search_sort.sort_students_by_email(self.storage, descending=True)
        else:
            print('Invalid option.\n')
            return
        print(self._format_student_table(results))
        print(f'Operation completed in {elapsed:.2f} ms.\n')

    def _courses_menu(self) -> None:
        while True:
            print('\n--- Course Management ---')
            print('1) List courses')
            print('2) Add course')
            print('3) Delete course')
            print('4) Modify course')
            print('5) Back')
            choice = input('Choose an option: ').strip()
            if choice == '1':
                courses = self.storage.list_courses()
                rows = [
                    [course.course_id, course.course_name, course.description, str(course.credits)]
                    for course in courses
                ]
                print(self._render_table(['Course', 'Name', 'Description', 'Credits'], rows))
                print()
            elif choice == '2':
                self._add_course()
            elif choice == '3':
                self._delete_course()
            elif choice == '4':
                self._modify_course()
            elif choice == '5':
                return
            else:
                print('Invalid option.\n')

    def _add_course(self) -> None:
        course_id = self._prompt_required('Course ID: ').upper()
        name = self._prompt_required('Course name: ')
        description = self._prompt_required('Description: ')
        credits = self._prompt_int('Credits: ')
        course = Course(course_id, name, description, credits)
        try:
            course.add_new_course()
            print('Course added.\n')
        except StorageError as exc:
            print(f'Error: {exc}\n')

    def _delete_course(self) -> None:
        course_id = self._prompt_required('Course ID to delete: ')
        try:
            self.storage.delete_course(course_id)
            print('Course deleted.\n')
        except StorageError as exc:
            print(f'Error: {exc}\n')

    def _modify_course(self) -> None:
        course_id = self._prompt_required('Course ID to modify: ')
        course = self.storage.get_course(course_id)
        if not course:
            print('Course not found.\n')
            return
        print('Press Enter to keep current values.')
        name = input(f'Course name [{course.course_name}]: ') or course.course_name
        description = input(f'Description [{course.description}]: ') or course.description
        credits_input = input(f'Credits [{course.credits}]: ')
        updates: Dict[str, object] = {'course_name': name, 'description': description}
        if credits_input:
            updates['credits'] = int(credits_input)
        try:
            course.modify_course(**updates)
            print('Course updated.\n')
        except (ValueError, StorageError) as exc:
            print(f'Error: {exc}\n')

    def _professors_menu(self) -> None:
        while True:
            print('\n--- Professor Management ---')
            print('1) List professors')
            print('2) Add professor')
            print('3) Delete professor')
            print('4) Modify professor')
            print('5) Show course details by professor')
            print('6) Show course roster for professor')
            print('7) Back')
            choice = input('Choose an option: ').strip()
            if choice == '1':
                self._show_professor_directory()
            elif choice == '2':
                self._add_professor()
            elif choice == '3':
                self._delete_professor()
            elif choice == '4':
                self._modify_professor()
            elif choice == '5':
                self._show_course_by_professor()
            elif choice == '6':
                self._show_professor_roster()
            elif choice == '7':
                return
            else:
                print('Invalid option.\n')

    def _add_professor(self) -> None:
        name = self._prompt_required('Professor name: ')
        rank = self._prompt_required('Rank: ')
        course_id = self._prompt_required('Course ID: ').upper()
        email = self._prompt_required('Email (ID): ').lower()
        professor = Professor(email, name, rank, course_id, email)
        try:
            professor.add_new_professor()
            print('Professor added.\n')
        except StorageError as exc:
            print(f'Error: {exc}\n')

    def _delete_professor(self) -> None:
        professor_id = self._prompt_required('Professor ID to delete: ')
        try:
            self.storage.delete_professor(professor_id)
            print('Professor deleted.\n')
        except StorageError as exc:
            print(f'Error: {exc}\n')

    def _modify_professor(self) -> None:
        professor_id = self._prompt_required('Professor ID to modify: ')
        professor = self.storage.get_professor(professor_id)
        if not professor:
            print('Professor not found.\n')
            return
        print('Press Enter to keep current values.')
        name = input(f'Name [{professor.professor_name}]: ') or professor.professor_name
        rank = input(f'Rank [{professor.rank}]: ') or professor.rank
        course_id = input(f'Course ID [{professor.course_id}]: ') or professor.course_id
        updates = {'professor_name': name, 'rank': rank, 'course_id': course_id}
        try:
            professor.modify_professor_details(**updates)
            print('Professor updated.\n')
        except StorageError as exc:
            print(f'Error: {exc}\n')

    def _show_course_by_professor(self) -> None:
        professor_id = self._prompt_required('Professor ID: ')
        professor = self.storage.get_professor(professor_id)
        if not professor:
            print('Professor not found.\n')
            return
        course = professor.show_course_details_by_professor()
        rows: List[List[str]] = []
        if course:
            rows.append([course.course_id, course.course_name, course.description, str(course.credits)])
        print(self._render_table(['Course', 'Name', 'Description', 'Credits'], rows))
        print()

    def _show_professor_roster(self) -> None:
        professor_id = self._prompt_required('Professor ID: ')
        professor = self.storage.get_professor(professor_id)
        if not professor:
            print('Professor not found.\n')
            return
        students = professor.list_students()
        if not students:
            print('No students assigned to this professor.\n')
            return
        print(self._format_student_table(students))
        print()

    def _reports_menu(self) -> None:
        print('\n--- Reports ---')
        print('1) Student-wise grades')
        print('2) Course-wise grades')
        print('3) Professor-wise grades')
        print('4) Sorted by grade')
        choice = input('Choose a report: ').strip()
        if choice == '1':
            print(reports.student_grade_report(self.storage))
        elif choice == '2':
            print(reports.course_grade_report(self.storage))
        elif choice == '3':
            print(reports.professor_grade_report(self.storage))
        elif choice == '4':
            print(reports.sorted_students_by_grade(self.storage))
        else:
            print('Invalid option.')
        print()

    def _stats_menu(self) -> None:
        course_stats = stats.calculate_course_stats(self.storage)
        global_stats = stats.calculate_global_stats(self.storage)
        print(stats.format_stats_table(course_stats, global_stats))
        print()

    def _switch_backend(self) -> None:
        print('Current backend:', self.storage.backend_label())
        print('1) Use list')
        print('2) Use linked list')
        choice = input('Choose backend: ').strip()
        target = 'list' if choice == '1' else 'linked_list' if choice == '2' else None
        if not target:
            print('Invalid choice.\n')
            return
        try:
            self.storage.switch_backend(target)
            print(f'Switched to {self.storage.backend_label()}.\n')
        except ValueError as exc:
            print(f'Error: {exc}\n')

    def _change_password(self) -> None:
        if not self.current_user:
            return
        current = getpass('Current password: ')
        if not self.current_user.login(current):
            print('Incorrect current password.\n')
            return
        new_password = getpass('New password: ')
        confirm = getpass('Confirm new password: ')
        if new_password != confirm:
            print('Passwords do not match.\n')
            return
        self.current_user.change_password(new_password)
        print('Password updated.\n')

    @staticmethod
    def _prompt_required(message: str) -> str:
        while True:
            value = input(message).strip()
            if value:
                return value
            print('Value cannot be empty.')

    @staticmethod
    def _prompt_int(message: str) -> int:
        while True:
            raw = input(message).strip()
            try:
                return int(raw)
            except ValueError:
                print('Enter a valid integer.')

    def _collect_enrollments(self, existing: Optional[List[CourseEnrollment]] = None) -> List[CourseEnrollment]:
        enrollments: List[CourseEnrollment] = []
        if existing is not None:
            print('Enter new enrollments. Leave course ID blank to keep current list.')
        while True:
            course_id = input('Course ID (blank to finish): ').strip()
            if not course_id:
                if enrollments:
                    break
                if existing is not None:
                    return existing
                print('At least one enrollment required.')
                continue
            grade = self._prompt_required('Grade: ').upper()
            marks = self._prompt_int('Marks: ')
            enrollments.append(CourseEnrollment(course_id, grade, marks))
        return enrollments

    def _render_table(self, headers: List[str], rows: Iterable[Iterable[str]]) -> str:
        header_list = [str(h) for h in headers]
        row_list = [list(map(str, row)) for row in rows]
        widths = [len(h) for h in header_list]
        for row in row_list:
            for idx, cell in enumerate(row):
                widths[idx] = max(widths[idx], len(cell))
        header_line = ' | '.join(header_list[idx].ljust(widths[idx]) for idx in range(len(header_list)))
        separator = '-+-'.join('-' * widths[idx] for idx in range(len(header_list)))
        lines = [header_line, separator]
        if row_list:
            for row in row_list:
                lines.append(' | '.join(row[idx].ljust(widths[idx]) for idx in range(len(header_list))))
        else:
            lines.append('(no records)')
        return '\n'.join(lines)

    def _format_enrollment_summary(self, student: Student) -> str:
        if not student.enrollments:
            return '-'
        enrollments = sorted(student.enrollments, key=lambda en: en.course_id)
        return ', '.join(f'{en.course_id}({en.grade}/{en.marks})' for en in enrollments)

    def _format_student_table(self, students: Iterable[Student]) -> str:
        students = list(students)
        students.sort(key=lambda s: (s.last_name.lower(), s.first_name.lower(), s.email_address))
        rows = [
            [
                student.student_id or '-',
                student.first_name,
                student.last_name,
                student.email_address,
                self._format_enrollment_summary(student),
            ]
            for student in students
        ]
        return self._render_table(['ID', 'First Name', 'Last Name', 'Email', 'Enrollments'], rows)

    def _show_professor_directory(self) -> None:
        print(self._format_professor_table(self.storage.list_professors()))
        print()

    def _format_professor_table(self, professors: Iterable[Professor]) -> str:
        professors = list(professors)
        professors.sort(key=lambda p: p.professor_name.lower())
        rows = []
        for professor in professors:
            course = self.storage.get_course(professor.course_id)
            if course:
                course_label = f'{course.course_id} - {course.course_name}'
                description = course.description
            else:
                course_label = professor.course_id
                description = '-'
            rows.append([professor.professor_name, professor.email_address, course_label, description])
        return self._render_table(['Professor', 'Email', 'Course', 'Description'], rows)

    def _format_grades_table(self, grades: Dict[str, str]) -> str:
        rows = [[course_id, grades[course_id]] for course_id in sorted(grades)]
        return self._render_table(['Course', 'Grade'], rows)

    def _format_marks_table(self, marks: Dict[str, int]) -> str:
        rows = [[course_id, str(marks[course_id])] for course_id in sorted(marks)]
        return self._render_table(['Course', 'Marks'], rows)

    def _format_course_details_table(self, student: Student) -> str:
        rows: List[List[str]] = []
        for enrollment in sorted(student.enrollments, key=lambda e: e.course_id):
            course = self.storage.get_course(enrollment.course_id)
            if course:
                course_name = course.course_name
                description = course.description
                credits = str(course.credits)
            else:
                course_name = '-'
                description = '-'
                credits = '-'
            rows.append([
                enrollment.course_id,
                course_name,
                description,
                credits,
                enrollment.grade,
                str(enrollment.marks),
            ])
        return self._render_table(['Course', 'Name', 'Description', 'Credits', 'Grade', 'Marks'], rows)

    def _format_student_professors_table(self, student: Student) -> str:
        rows: List[List[str]] = []
        for enrollment in sorted(student.enrollments, key=lambda e: e.course_id):
            professor = self.storage.professor_by_course(enrollment.course_id)
            if professor:
                name = professor.professor_name
                email = professor.email_address
            else:
                name = 'Not assigned'
                email = '-'
            rows.append([enrollment.course_id, name, email])
        return self._render_table(['Course', 'Professor', 'Email'], rows)

def main() -> None:
    app = CheckMyGradeApp()
    app.run()
if __name__ == '__main__':
    main()
