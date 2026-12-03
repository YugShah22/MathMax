"""
Unit tests for mock AI grading engine.
"""
from __future__ import annotations

from app.utils.mock_grader import grade_submission


def test_grade_submission_structure_and_bounds():
    res = grade_submission("uploads/answer/sample_file.pdf", "Calculus Midterm")
    assert "score" in res
    assert "feedback" in res
    assert "qBreakdown" in res

    assert 0 <= res["score"] <= 100
    assert len(res["qBreakdown"]) == 10
    for q in res["qBreakdown"]:
        assert 4 <= q["got"] <= 10
        assert q["full"] == 10

    # Deterministic: same file_path produces same output
    res2 = grade_submission("uploads/answer/sample_file.pdf", "Calculus Midterm")
    assert res == res2


def test_grade_submission_feedback_text():
    res = grade_submission("uploads/answer/test.pdf", "Analysis Exam")
    assert "Analysis Exam" in res["feedback"]

