"""
Unit tests for code generation utilities.
"""
from __future__ import annotations

import re
from app.utils.code_gen import generate_code, generate_join_code, JOIN_CODE_CHARS


def test_generate_code_format():
    # Multi-word paper title
    code = generate_code("Calculus I", "Midterm Exam", 1)
    assert code == "CAL-ME-01"

    # Single-word paper title
    code2 = generate_code("Algebra", "Final", 2)
    assert code2 == "ALG-FI-02"

    # Special characters stripped in subject name
    code3 = generate_code("Math & Logic", "Quiz Three", 12)
    assert code3 == "MAT-QT-12"
    assert re.match(r"^[A-Z]{3}-[A-Z]{2}-\d{2}$", code3)


def test_generate_join_code_format_and_charset():
    for _ in range(50):
        join_code = generate_join_code("Advanced Physics")
        assert len(join_code) == 8
        prefix, rand = join_code.split("-")
        assert prefix == "ADV"
        assert len(rand) == 4
        # Assert none of the ambiguous characters I, O, 0, 1 are in rand
        assert "I" not in rand
        assert "O" not in rand
        assert "0" not in rand
        assert "1" not in rand
        assert all(c in JOIN_CODE_CHARS for c in rand)
