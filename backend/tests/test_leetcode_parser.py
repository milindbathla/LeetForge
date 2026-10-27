"""Tests for HTML parsing, example extraction, and problem normalization."""

import json
from pathlib import Path

import pytest

from app.leetcode.exceptions import ProblemParseError
from app.leetcode.parser import (
    extract_constraints,
    extract_cpp_starter_code,
    extract_examples,
    extract_topic_tags,
    html_to_plain_text,
    parse_problem_data,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "leetcode"


def _load_fixture(filename: str) -> dict:
    """Helper to load a JSON fixture file."""
    with open(FIXTURES_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


def test_html_to_plain_text_converts_markup_and_preserves_math() -> None:
    """Verify HTML text conversion converts tags, exponents, subscripts, and bullets."""
    sample_html = (
        "<p>Given an array <code>nums</code> of size 10<sup>4</sup>.</p>"
        "<p>Elements satisfy -10<sup>9</sup> &lt;= nums<sub>i</sub> &lt;= 10<sup>9</sup>.</p>"
        "<ul><li>First condition</li><li>Second condition</li></ul>"
    )
    text = html_to_plain_text(sample_html)

    assert "10^4" in text
    assert "nums_i" in text
    assert "-10^9 <= nums_i <= 10^9" in text
    assert "- First condition" in text
    assert "- Second condition" in text


def test_html_to_plain_text_empty_input() -> None:
    """Verify empty or None HTML returns empty string."""
    assert html_to_plain_text("") == ""
    assert html_to_plain_text(None) == ""


def test_extract_constraints_from_two_sum_fixture() -> None:
    """Verify constraint extraction on Two Sum fixture."""
    data = _load_fixture("two_sum.json")
    content_html = data["data"]["question"]["content"]
    constraints = extract_constraints(content_html)

    assert len(constraints) == 4
    assert any("2 <= nums.length <= 10^4" in c for c in constraints)
    assert any("-10^9" in c and "nums[i]" in c for c in constraints)
    assert any("Only one valid answer exists" in c for c in constraints)


def test_extract_constraints_from_valid_parentheses_fixture() -> None:
    """Verify constraint extraction on Valid Parentheses fixture."""
    data = _load_fixture("valid_parentheses.json")
    content_html = data["data"]["question"]["content"]
    constraints = extract_constraints(content_html)

    assert len(constraints) == 2
    assert any("1 <= s.length <= 10^4" in c for c in constraints)
    assert any("parentheses only" in c for c in constraints)


def test_extract_constraints_from_binary_tree_inorder_fixture() -> None:
    """Verify constraint extraction on Binary Tree Inorder Traversal fixture."""
    data = _load_fixture("binary_tree_inorder.json")
    content_html = data["data"]["question"]["content"]
    constraints = extract_constraints(content_html)

    assert len(constraints) == 2
    assert any("range [0, 100]" in c for c in constraints)
    assert any("-100 <= Node.val <= 100" in c for c in constraints)


def test_extract_constraints_missing_section() -> None:
    """Verify HTML without constraints returns empty list."""
    assert extract_constraints("<p>No constraints mentioned here.</p>") == []


def test_extract_examples_from_two_sum_fixture() -> None:
    """Verify structured example extraction from Two Sum fixture."""
    data = _load_fixture("two_sum.json")
    content_html = data["data"]["question"]["content"]
    examples = extract_examples(content_html)

    assert len(examples) == 3
    assert examples[0].input == "nums = [2,7,11,15], target = 9"
    assert examples[0].output == "[0,1]"
    assert examples[0].explanation is not None

    assert examples[1].input == "nums = [3,2,4], target = 6"
    assert examples[1].output == "[1,2]"


def test_extract_examples_from_valid_parentheses_fixture() -> None:
    """Verify structured example extraction from Valid Parentheses fixture (example-block divs)."""
    data = _load_fixture("valid_parentheses.json")
    content_html = data["data"]["question"]["content"]
    examples = extract_examples(content_html)

    assert len(examples) == 5
    assert examples[0].input == 's = "()"'
    assert examples[0].output == "true"
    assert examples[2].input == 's = "(]"'
    assert examples[2].output == "false"


def test_extract_examples_from_binary_tree_inorder_fixture() -> None:
    """Verify example extraction on binary tree fixture."""
    data = _load_fixture("binary_tree_inorder.json")
    content_html = data["data"]["question"]["content"]
    examples = extract_examples(content_html)

    assert len(examples) == 4
    assert examples[0].input == "root = [1,null,2,3]"
    assert examples[0].output == "[1,3,2]"
    assert examples[2].input == "root = []"
    assert examples[2].output == "[]"


def test_extract_examples_from_classic_pre_block() -> None:
    """Verify example extraction from classic <pre> blocks."""
    html_markup = (
        "<p><strong>Example 1:</strong></p>"
        "<pre>\n"
        "<strong>Input:</strong> n = 5\n"
        "<strong>Output:</strong> 120\n"
        "<strong>Explanation:</strong> 5! = 120\n"
        "</pre>"
    )
    examples = extract_examples(html_markup)

    assert len(examples) == 1
    assert examples[0].input == "n = 5"
    assert examples[0].output == "120"
    assert examples[0].explanation == "5! = 120"


def test_extract_cpp_starter_code() -> None:
    """Verify C++ snippet extraction by language slug."""
    snippets = [
        {"lang": "Python3", "langSlug": "python3", "code": "class Solution: pass"},
        {"lang": "C++", "langSlug": "cpp", "code": "class Solution {\npublic:\n    int solve() {}\n};"},
    ]
    cpp_code = extract_cpp_starter_code(snippets)
    assert cpp_code == "class Solution {\npublic:\n    int solve() {}\n};"

    assert extract_cpp_starter_code(None) is None
    assert extract_cpp_starter_code([]) is None
    assert extract_cpp_starter_code([{"lang": "Java", "langSlug": "java", "code": "..."}]) is None


def test_extract_topic_tags() -> None:
    """Verify topic tag extraction."""
    raw_tags = [
        {"name": "Array", "slug": "array"},
        {"name": "Hash Table", "slug": "hash-table"},
    ]
    tags = extract_topic_tags(raw_tags)
    assert tags == ["Array", "Hash Table"]
    assert extract_topic_tags(None) == []


def test_parse_problem_data_from_fixture() -> None:
    """Verify parsing full GraphQL question dictionary into LeetCodeProblem."""
    data = _load_fixture("two_sum.json")
    question_data = data["data"]["question"]

    problem = parse_problem_data(question_data)

    assert problem.problem_id == 1
    assert problem.title == "Two Sum"
    assert problem.slug == "two-sum"
    assert problem.difficulty == "Easy"
    assert problem.is_paid_only is False
    assert problem.cpp_starter_code is not None
    assert "class Solution" in problem.cpp_starter_code
    assert len(problem.constraints) == 4
    assert len(problem.examples) == 3
    assert problem.topic_tags == ["Array", "Hash Table"]
    assert problem.source_url == "https://leetcode.com/problems/two-sum/"


def test_parse_problem_data_invalid_payload_raises_error() -> None:
    """Verify invalid payloads raise ProblemParseError."""
    with pytest.raises(ProblemParseError):
        parse_problem_data("not a dictionary")

    with pytest.raises(ProblemParseError):
        parse_problem_data({"title": "No ID"})
