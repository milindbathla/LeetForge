"""HTML parsing and normalization utilities for LeetCode problem data."""

import html
import re
from typing import Any

from bs4 import BeautifulSoup

from app.leetcode.exceptions import ProblemParseError
from app.leetcode.schemas import LeetCodeProblem, ProblemExample


def _prepare_soup(html_content: str) -> BeautifulSoup:
    """Preprocess HTML content into a BeautifulSoup tree with mathematical conversions."""
    if not html_content:
        return BeautifulSoup("", "html.parser")

    # Unescape initial entities and normalize non-breaking spaces
    normalized = html.unescape(html_content).replace("\xa0", " ")
    soup = BeautifulSoup(normalized, "html.parser")

    # Convert mathematical superscripts (e.g., 10<sup>4</sup> -> 10^4)
    for sup in soup.find_all("sup"):
        sup.replace_with(f"^{sup.get_text(strip=True)}")

    # Convert mathematical subscripts (e.g., nums<sub>i</sub> -> nums[i] or nums_i)
    for sub in soup.find_all("sub"):
        sub.replace_with(f"_{sub.get_text(strip=True)}")

    # Replace <br> with newlines
    for br in soup.find_all("br"):
        br.replace_with("\n")

    # Ensure code tags have boundary spacing so text doesn't merge
    for code in soup.find_all("code"):
        code.insert_before(" ")
        code.insert_after(" ")

    return soup


def html_to_plain_text(html_content: str) -> str:
    """Convert problem description HTML to structured, human-readable text.

    Preserves paragraphs, list items, mathematical formulas, and significant whitespace.
    """
    if not html_content:
        return ""

    soup = _prepare_soup(html_content)

    # Separate block-level elements with paragraph breaks
    for block in soup.find_all(["p", "div", "pre", "h1", "h2", "h3", "h4", "h5", "h6"]):
        block.insert_before("\n\n")

    # Format list items with a bullet prefix
    for li in soup.find_all("li"):
        li.insert_before("\n- ")

    # Extract text with natural inline flow
    raw_text = soup.get_text()

    # Clean redundant whitespace while preserving paragraph breaks
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw_text.splitlines()]
    lines = [re.sub(r"\s+([.,;:])", r"\1", line) for line in lines]

    cleaned_lines: list[str] = []
    blank_run = 0

    for line in lines:
        if not line:
            blank_run += 1
            if blank_run <= 1:
                cleaned_lines.append("")
        else:
            blank_run = 0
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()


def extract_constraints(html_content: str) -> list[str]:
    """Extract input and mathematical constraints from problem HTML.

    Returns a list of individual constraint strings, preserving operators and exponents.
    """
    if not html_content:
        return []

    soup = _prepare_soup(html_content)
    constraints: list[str] = []

    # Look for headings or tags indicating constraints
    for tag in soup.find_all(["strong", "b", "p", "h3", "h4"]):
        tag_text = tag.get_text().strip().lower()
        if "constraint" in tag_text:
            # Check for adjacent or subsequent <ul> tag
            candidate_ul = tag.find_next("ul")
            if candidate_ul:
                for li in candidate_ul.find_all("li"):
                    raw = li.get_text()
                    cleaned = re.sub(r"\s+", " ", raw).strip()
                    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
                    if cleaned:
                        constraints.append(cleaned)
                if constraints:
                    return constraints

    # Fallback: scan for list items in a section containing 'Constraints:'
    text_content = html_to_plain_text(html_content)
    match = re.search(r"Constraints:\s*\n((?:[•\-\*]\s*.*\n?)+)", text_content, re.IGNORECASE)
    if match:
        raw_items = match.group(1).splitlines()
        for item in raw_items:
            cleaned = re.sub(r"^[•\-\*]\s*", "", item).strip()
            if cleaned:
                constraints.append(cleaned)

    return constraints


def _parse_example_block_text(text: str) -> ProblemExample | None:
    """Parse text from an individual example section into input, output, and explanation."""
    if not text.strip():
        return None

    inp_match = re.search(
        r"Input:\s*(.*?)(?=\n\s*(?:Output:|Explanation:)|$)", text, re.DOTALL | re.IGNORECASE
    )
    out_match = re.search(
        r"Output:\s*(.*?)(?=\n\s*(?:Explanation:|Input:)|$)", text, re.DOTALL | re.IGNORECASE
    )
    exp_match = re.search(r"Explanation:\s*(.*?)$", text, re.DOTALL | re.IGNORECASE)

    inp = inp_match.group(1).strip() if inp_match else None
    out = out_match.group(1).strip() if out_match else None
    exp = exp_match.group(1).strip() if exp_match else None

    if inp or out:
        return ProblemExample(input=inp, output=out, explanation=exp)
    return None


def extract_examples(html_content: str) -> list[ProblemExample]:
    """Extract structured examples (input, output, explanation) from problem HTML."""
    if not html_content:
        return []

    soup = _prepare_soup(html_content)
    examples: list[ProblemExample] = []

    # Format 1: Modern LeetCode markup with <div class="example-block">
    example_blocks = soup.find_all("div", class_="example-block")
    if example_blocks:
        for block in example_blocks:
            text = block.get_text(separator="\n").strip()
            parsed = _parse_example_block_text(text)
            if parsed:
                examples.append(parsed)
        if examples:
            return examples

    # Format 2: Classic <pre> tags containing Input and Output
    pre_tags = soup.find_all("pre")
    if pre_tags:
        for pre in pre_tags:
            text = pre.get_text(separator="\n").strip()
            if "input:" in text.lower() or "output:" in text.lower():
                parsed = _parse_example_block_text(text)
                if parsed:
                    examples.append(parsed)
        if examples:
            return examples

    # Format 3: Paragraph-separated examples (e.g., Example 1: ... Example 2: ...)
    full_text = soup.get_text(separator="\n")
    sections = re.split(r"(?:Example\s+\d+:|Example:)", full_text, flags=re.IGNORECASE)
    for section in sections[1:]:
        # Truncate at constraints section if attached
        if "constraints:" in section.lower():
            section = re.split(r"constraints:", section, flags=re.IGNORECASE)[0]
        parsed = _parse_example_block_text(section.strip())
        if parsed and (parsed.input or parsed.output):
            examples.append(parsed)

    return examples


def extract_cpp_starter_code(code_snippets: list[dict[str, Any]] | None) -> str | None:
    """Extract C++ starter template code from GraphQL codeSnippets list."""
    if not code_snippets:
        return None

    for snippet in code_snippets:
        lang_slug = snippet.get("langSlug", "").lower()
        lang_name = snippet.get("lang", "").lower()
        if lang_slug == "cpp" or lang_name in ("c++", "cpp"):
            code = snippet.get("code")
            return code.strip() if isinstance(code, str) else None

    return None


def extract_topic_tags(topic_tags: list[dict[str, Any]] | None) -> list[str]:
    """Extract topic tag names from GraphQL topicTags list."""
    if not topic_tags:
        return []

    names: list[str] = []
    for tag in topic_tags:
        name = tag.get("name")
        if isinstance(name, str) and name.strip():
            names.append(name.strip())
    return names


def parse_problem_data(
    raw_data: dict[str, Any],
    fallback_problem_id: int | None = None,
) -> LeetCodeProblem:
    """Parse raw GraphQL question dictionary into a validated LeetCodeProblem model.

    Args:
        raw_data: Dictionary extracted from data.question in GraphQL response.
        fallback_problem_id: Optional ID to fall back on if questionFrontendId is missing.

    Returns:
        LeetCodeProblem: Normalized, validated domain model.

    Raises:
        ProblemParseError: If critical fields cannot be parsed or validated.
    """
    if not isinstance(raw_data, dict):
        raise ProblemParseError("Invalid problem payload: expected a dictionary.")

    # Determine problem frontend ID
    raw_id = raw_data.get("questionFrontendId")
    if raw_id is not None:
        try:
            problem_id = int(raw_id)
        except (ValueError, TypeError):
            problem_id = fallback_problem_id if fallback_problem_id else 0
    elif fallback_problem_id:
        problem_id = fallback_problem_id
    else:
        raise ProblemParseError("Missing questionFrontendId in problem payload.")

    title = str(raw_data.get("title") or f"Problem {problem_id}").strip()
    slug = str(raw_data.get("titleSlug") or "").strip()
    difficulty = str(raw_data.get("difficulty") or "Unknown").strip()
    is_paid_only = bool(raw_data.get("isPaidOnly", False))

    content_html = raw_data.get("content") or ""
    description_text = html_to_plain_text(content_html)
    constraints = extract_constraints(content_html)
    examples = extract_examples(content_html)

    example_testcases = raw_data.get("exampleTestcases")
    if isinstance(example_testcases, str):
        example_testcases = example_testcases.strip()
    else:
        example_testcases = None

    cpp_starter_code = extract_cpp_starter_code(raw_data.get("codeSnippets"))
    topic_tags = extract_topic_tags(raw_data.get("topicTags"))

    source_url = f"https://leetcode.com/problems/{slug}/" if slug else ""

    return LeetCodeProblem(
        problem_id=problem_id,
        title=title,
        slug=slug,
        difficulty=difficulty,
        description_html=content_html,
        description_text=description_text,
        constraints=constraints,
        examples=examples,
        example_testcases=example_testcases,
        cpp_starter_code=cpp_starter_code,
        topic_tags=topic_tags,
        is_paid_only=is_paid_only,
        source_url=source_url,
    )
