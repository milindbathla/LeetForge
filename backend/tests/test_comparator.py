"""Unit tests for the output comparator engine."""

import math

from app.execution.comparator import compare_outputs
from app.models.test_case import ComparisonStrategy


def test_compare_outputs_exact_match() -> None:
    """Verify exact match for scalars, strings, and vectors."""
    assert compare_outputs(42, 42, ComparisonStrategy.EXACT_MATCH) is True
    assert compare_outputs(42, 43, ComparisonStrategy.EXACT_MATCH) is False
    assert compare_outputs("hello", "hello", ComparisonStrategy.EXACT_MATCH) is True
    assert compare_outputs("hello", "world", ComparisonStrategy.EXACT_MATCH) is False
    assert compare_outputs([1, 2, 3], [1, 2, 3], ComparisonStrategy.EXACT_MATCH) is True
    assert compare_outputs([1, 2, 3], [3, 2, 1], ComparisonStrategy.EXACT_MATCH) is False
    assert compare_outputs([[1, 2], [3]], [[1, 2], [3]], ComparisonStrategy.EXACT_MATCH) is True


def test_compare_outputs_order_insensitive_array() -> None:
    """Verify order-insensitive array multiset comparisons."""
    assert compare_outputs([0, 1], [1, 0], ComparisonStrategy.ORDER_INSENSITIVE_ARRAY) is True
    assert compare_outputs([2, 1, 2], [1, 2, 2], ComparisonStrategy.ORDER_INSENSITIVE_ARRAY) is True
    assert compare_outputs([2, 1, 2], [2, 1, 1], ComparisonStrategy.ORDER_INSENSITIVE_ARRAY) is False
    assert compare_outputs([1, 2], [1, 2, 3], ComparisonStrategy.ORDER_INSENSITIVE_ARRAY) is False

    # Nested arrays
    assert compare_outputs([[1, 2], [3, 4]], [[3, 4], [1, 2]], ComparisonStrategy.ORDER_INSENSITIVE_ARRAY) is True


def test_compare_outputs_float_tolerance() -> None:
    """Verify floating point comparisons with tolerance."""
    assert compare_outputs(3.1415926, 3.1415927, ComparisonStrategy.FLOAT_TOLERANCE, float_tolerance=1e-5) is True
    assert compare_outputs(3.14, 3.15, ComparisonStrategy.FLOAT_TOLERANCE, float_tolerance=1e-5) is False
    assert compare_outputs([1.0, 2.0], [1.000001, 2.0], ComparisonStrategy.FLOAT_TOLERANCE) is True
    assert compare_outputs(float("nan"), float("nan"), ComparisonStrategy.FLOAT_TOLERANCE) is True
    assert compare_outputs(float("inf"), float("inf"), ComparisonStrategy.FLOAT_TOLERANCE) is True
    assert compare_outputs(float("inf"), float("-inf"), ComparisonStrategy.FLOAT_TOLERANCE) is False


def test_compare_outputs_none_handling() -> None:
    """Verify None edge cases across comparison strategies."""
    assert compare_outputs(None, None) is True
    assert compare_outputs(None, 42) is False
    assert compare_outputs([0], None) is False
