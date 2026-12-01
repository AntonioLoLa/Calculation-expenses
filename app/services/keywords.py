"""Vectorized keyword matching helpers shared by the parsers and analytics.

Everything here operates on whole pandas Series so the hot paths avoid
slow ``DataFrame.apply(..., axis=1)`` row loops.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd


def _compile_pattern(keywords: list[str]) -> str | None:
    """Build a single case-insensitive regex that matches any keyword.

    Keywords are escaped so that characters such as ``.`` in ``"trf."`` are
    treated literally, matching the original substring semantics.
    """
    if not keywords:
        return None
    return "|".join(re.escape(k) for k in keywords)


def contains_any(descriptions: pd.Series[Any], keywords: list[str]) -> pd.Series[Any]:
    """Return a boolean Series flagging rows whose description contains any keyword."""
    pattern = _compile_pattern(keywords)
    if pattern is None:
        return pd.Series(False, index=descriptions.index)
    return descriptions.str.contains(pattern, case=False, regex=True, na=False)


def correct_amount_sign(
    amounts: pd.Series[Any],
    descriptions: pd.Series[Any],
    income_keywords: list[str],
    expense_keywords: list[str],
) -> pd.Series[Any]:
    """Correct transaction signs from description keywords.

    Income keywords force a positive amount, expense keywords force a negative
    one; rows matching neither keep their original sign.
    """
    is_income = contains_any(descriptions, income_keywords)
    is_expense = contains_any(descriptions, expense_keywords)

    corrected = amounts.copy()
    corrected = corrected.mask(is_income & (amounts < 0), amounts.abs())
    return corrected.mask(is_expense & (amounts > 0), -amounts.abs())


def categorize(
    descriptions: pd.Series[Any], category_rules: dict[str, list[str]]
) -> pd.Series[Any]:
    """Assign a category to each description; unmatched rows become ``"other"``.

    The first matching rule (in insertion order) wins, mirroring the previous
    per-row behaviour while running vectorized.
    """
    result = pd.Series("other", index=descriptions.index, dtype="object")
    unassigned = pd.Series(True, index=descriptions.index)

    for category, keywords in category_rules.items():
        if not unassigned.any():
            break
        matches = contains_any(descriptions, keywords) & unassigned
        result = result.mask(matches, category)
        unassigned &= ~matches

    return result
