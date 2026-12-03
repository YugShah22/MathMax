"""
Mock AI grading engine ported from legacy MathMax.
Generates deterministic scores and step breakdowns.
"""
from __future__ import annotations


def _to_int32(val: int) -> int:
    val = val & 0xFFFFFFFF
    return (val ^ 0x80000000) - 0x80000000


def grade_submission(file_path: str, paper_title: str) -> dict:
    """
    Input:  file_path, paper_title
    Output: dict with score, feedback, qBreakdown: [{ got, full }]
    """
    seed = 0
    for ch in file_path:
        seed = _to_int32(_to_int32((seed << 5) - seed) + ord(ch))

    def rand(min_val: int, max_val: int) -> int:
        nonlocal seed
        seed = (seed * 16807 + 12345) & 0x7FFFFFFF
        return min_val + (seed % (max_val - min_val + 1))

    num_questions = 10
    max_per_q = 10
    breakdown = []
    total = 0

    for _ in range(num_questions):
        got = rand(4, max_per_q)
        breakdown.append({"got": got, "full": max_per_q})
        total += got

    score = round((total / (num_questions * max_per_q)) * 100)

    if score >= 90:
        feedback = (
            f'Excellent work on "{paper_title}". You demonstrated strong command across all questions. '
            "Minor deductions were in computation steps — double-check arithmetic in your final pass."
        )
    elif score >= 75:
        feedback = (
            f'Good performance on "{paper_title}". Core concepts are solid. '
            "Some marks were lost in questions requiring multi-step proofs — ensure you show all intermediate steps clearly."
        )
    elif score >= 60:
        feedback = (
            f'Fair attempt on "{paper_title}". Foundational understanding is present but several questions had incomplete solutions. '
            "Focus on practicing timed problem-solving to improve coverage."
        )
    else:
        feedback = (
            f'"{paper_title}" needs significant review. Multiple questions were either unanswered or had fundamental errors. '
            "Revisit the core theory and practice with worked examples before the next assessment."
        )

    return {"score": score, "feedback": feedback, "qBreakdown": breakdown}

