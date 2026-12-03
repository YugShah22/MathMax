"""
Code generation utilities for Papers and Subjects.
Matches format and charset used in legacy MathMax.
"""
from __future__ import annotations

import random
import re

JOIN_CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_code(subject_name: str, paper_title: str, seq: int) -> str:
    """
    Generates a unique QP code from subject name + paper title.
    Format: SUB-TT-NN  e.g. ALG-MT-01
    """
    sub_clean = re.sub(r"[^A-Za-z]", "", subject_name)[:3].upper()
    sub = sub_clean if sub_clean else "SUB"

    words = paper_title.strip().split()
    if len(words) >= 2:
        tit = (words[0][0] + words[1][0]).upper()
    else:
        tit_clean = re.sub(r"[^A-Za-z]", "", paper_title)[:2].upper()
        tit = tit_clean if tit_clean else "PP"

    num = str(seq).zfill(2)
    return f"{sub}-{tit}-{num}"


def generate_join_code(subject_name: str) -> str:
    """
    Generates a short join code for a subject.
    Format: ALG-7X3K  (3-letter prefix + 4 random alphanumeric from safe charset)
    """
    sub_clean = re.sub(r"[^A-Za-z]", "", subject_name)[:3].upper()
    prefix = sub_clean if sub_clean else "SUB"
    rand_chars = "".join(random.choice(JOIN_CODE_CHARS) for _ in range(4))
    return f"{prefix}-{rand_chars}"

