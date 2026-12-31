"""Grade scale and GPA calculation."""

GRADE_POINTS = {
    "A": 4.0,
    "A-": 3.7,
    "B+": 3.3,
    "B": 3.0,
    "B-": 2.7,
    "C+": 2.3,
    "C": 2.0,
    "D": 1.0,
    "F": 0.0,
}


def calculate_gpa(results) -> float | None:
    """Credit-weighted GPA from (grade, credits) pairs. Ungraded courses are ignored."""
    graded = [(GRADE_POINTS[grade], credits) for grade, credits in results if grade]
    total_credits = sum(credits for _, credits in graded)
    if not total_credits:
        return None
    return round(sum(points * credits for points, credits in graded) / total_credits, 2)
