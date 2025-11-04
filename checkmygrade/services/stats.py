from __future__ import annotations
from statistics import mean, median
from typing import Dict, Iterable, Tuple
from services.storage import StorageManager

def calculate_course_stats(storage: StorageManager) -> Dict[str, Dict[str, float]]:
    stats: Dict[str, Dict[str, float]] = {}
    marks_by_course: Dict[str, list[int]] = {}
    for student in storage.list_students():
        for enrollment in student.enrollments:
            marks_by_course.setdefault(enrollment.course_id, []).append(enrollment.marks)
    for course in storage.list_courses():
        marks = marks_by_course.get(course.course_id, [])
        if marks:
            stats[course.course_id] = {'average': float(mean(marks)), 'median': float(median(marks))}
        else:
            stats[course.course_id] = {'average': 0.0, 'median': 0.0}
    return stats

def calculate_global_stats(storage: StorageManager) -> Dict[str, float]:
    marks = [enrollment.marks for student in storage.list_students() for enrollment in student.enrollments]
    if not marks:
        return {'average': 0.0, 'median': 0.0}
    return {'average': float(mean(marks)), 'median': float(median(marks))}

def format_stats_table(course_stats: Dict[str, Dict[str, float]], global_stats: Dict[str, float]) -> str:
    headers = ['Course', 'Average', 'Median']
    rows = []
    for course_id, metrics in sorted(course_stats.items()):
        rows.append([course_id, f"{metrics['average']:.2f}", f"{metrics['median']:.2f}"])
    rows.append(['GLOBAL', f"{global_stats['average']:.2f}", f"{global_stats['median']:.2f}"])
    widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(str(cell)))
    header_line = ' | '.join((headers[idx].ljust(widths[idx]) for idx in range(len(headers))))
    separator = '-+-'.join(('-' * widths[idx] for idx in range(len(headers))))
    body = [' | '.join((str(cell).ljust(widths[idx]) for idx, cell in enumerate(row))) for row in rows]
    return '\n'.join([header_line, separator, *body])
