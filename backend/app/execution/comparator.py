"""Output comparison engine supporting exact match, order-insensitive arrays, and tolerances."""

import json
import math
from collections import Counter
from typing import Any

from app.models.test_case import ComparisonStrategy


def _canonical_key(item: Any) -> str:
    """Generate a stable string representation for comparing arbitrary unhashable items."""
    try:
        return json.dumps(item, sort_keys=True)
    except Exception:
        return str(item)


def _compare_float(actual: Any, expected: Any, rel_tol: float = 1e-5, abs_tol: float = 1e-5) -> bool:
    """Compare float values or recursive float collections with tolerance."""
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        # Handle nan and inf
        if math.isnan(actual) and math.isnan(expected):
            return True
        if math.isinf(actual) or math.isinf(expected):
            return actual == expected
        return math.isclose(float(actual), float(expected), rel_tol=rel_tol, abs_tol=abs_tol)

    if isinstance(actual, (list, tuple)) and isinstance(expected, (list, tuple)):
        if len(actual) != len(expected):
            return False
        return all(_compare_float(a, e, rel_tol, abs_tol) for a, e in zip(actual, expected))

    return actual == expected


def compare_outputs(
    actual: Any,
    expected: Any,
    strategy: ComparisonStrategy = ComparisonStrategy.EXACT_MATCH,
    float_tolerance: float = 1e-5,
) -> bool:
    """Compare actual candidate output against expected or baseline output under a specified strategy.

    Args:
        actual: Output produced by candidate execution.
        expected: Target output to compare against (official expected or baseline output).
        strategy: ComparisonStrategy enum value.
        float_tolerance: Epsilon for floating point comparisons.

    Returns:
        bool: True if outputs are considered equivalent under the strategy, False otherwise.
    """
    if actual is None and expected is None:
        return True
    if actual is None or expected is None:
        return False

    if strategy in (ComparisonStrategy.EXACT_MATCH, ComparisonStrategy.IN_PLACE_MODIFICATION):
        return actual == expected

    if strategy == ComparisonStrategy.ORDER_INSENSITIVE_ARRAY:
        if not isinstance(actual, list) or not isinstance(expected, list):
            return actual == expected
        if len(actual) != len(expected):
            return False

        # Compare multiset equality using canonical serialization keys
        actual_counts = Counter(_canonical_key(x) for x in actual)
        expected_counts = Counter(_canonical_key(x) for x in expected)
        return actual_counts == expected_counts

    if strategy == ComparisonStrategy.FLOAT_TOLERANCE:
        return _compare_float(actual, expected, rel_tol=float_tolerance, abs_tol=float_tolerance)

    # Default fallback to exact match
    return actual == expected
