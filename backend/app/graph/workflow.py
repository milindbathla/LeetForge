"""LangGraph workflow definition and compilation factory for LeetForge."""

from typing import Any, Callable

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.config import Settings
from app.graph.nodes import GraphDependencies, GraphNodes
from app.graph.routing import (
    route_after_evaluation,
    route_after_failure_analysis,
    route_after_fetch,
    route_after_reflect_and_repair,
    route_after_solutions,
    route_after_tests,
)
from app.graph.state import LeetForgeState, create_initial_state
from app.leetcode.schemas import LeetCodeProblem
from app.models.evaluation import EvaluationSummary
from app.models.reflection import FailureDiagnostic, ReflectionResult
from app.models.solution import SolutionGenerationResult
from app.models.test_case import TestGenerationResult


def create_leetforge_workflow(
    deps: GraphDependencies | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    enable_checkpointing: bool = False,
    fetch_problem_fn: Callable[[int], LeetCodeProblem] | None = None,
    generate_solutions_fn: Callable[..., SolutionGenerationResult] | None = None,
    generate_tests_fn: Callable[..., TestGenerationResult] | None = None,
    evaluate_fn: Callable[..., EvaluationSummary] | None = None,
    analyze_failure_fn: Callable[..., FailureDiagnostic] | None = None,
    reflect_and_repair_fn: Callable[..., ReflectionResult] | None = None,
    max_repair_attempts: int | None = None,
    settings: Settings | None = None,
) -> CompiledStateGraph:
    """Build, wire, and compile the LeetForge StateGraph workflow with conditional self-repair.

    Args:
        deps: Optional pre-configured GraphDependencies container.
        checkpointer: Optional LangGraph checkpoint saver instance.
        enable_checkpointing: If True and checkpointer is None, uses an in-memory MemorySaver.
        fetch_problem_fn: Optional dependency override for problem retrieval.
        generate_solutions_fn: Optional dependency override for solution synthesis.
        generate_tests_fn: Optional dependency override for test generation.
        evaluate_fn: Optional dependency override for candidate evaluation.
        analyze_failure_fn: Optional dependency override for failure diagnosis.
        reflect_and_repair_fn: Optional dependency override for reflection repair.
        max_repair_attempts: Maximum permitted self-repair cycles (default: 3).
        settings: Optional application settings override.

    Returns:
        CompiledStateGraph: Compiled LangGraph workflow ready for invoke or stream.
    """
    resolved_deps = deps or GraphDependencies()
    if fetch_problem_fn is not None:
        resolved_deps.fetch_problem_fn = fetch_problem_fn
    if generate_solutions_fn is not None:
        resolved_deps.generate_solutions_fn = generate_solutions_fn
    if generate_tests_fn is not None:
        resolved_deps.generate_tests_fn = generate_tests_fn
    if evaluate_fn is not None:
        resolved_deps.evaluate_fn = evaluate_fn
    if analyze_failure_fn is not None:
        resolved_deps.analyze_failure_fn = analyze_failure_fn
    if reflect_and_repair_fn is not None:
        resolved_deps.reflect_and_repair_fn = reflect_and_repair_fn
    if max_repair_attempts is not None:
        resolved_deps.max_repair_attempts = max_repair_attempts
    if settings is not None:
        resolved_deps.settings = settings

    # Resolve checkpointer
    cp: BaseCheckpointSaver | None = checkpointer
    if cp is None and enable_checkpointing:
        cp = MemorySaver()

    nodes = GraphNodes(resolved_deps)
    builder = StateGraph(LeetForgeState)

    # 1. Register explicit workflow nodes
    builder.add_node("fetch_problem", nodes.fetch_problem)
    builder.add_node("generate_solutions", nodes.generate_solutions)
    builder.add_node("generate_tests", nodes.generate_tests)
    builder.add_node("evaluate_candidates", nodes.evaluate_candidates)
    builder.add_node("analyze_failure", nodes.analyze_failure)
    builder.add_node("reflect_and_repair", nodes.reflect_and_repair)
    builder.add_node("finalize_result", nodes.finalize_result)

    # 2. Add entrypoint edge
    builder.add_edge(START, "fetch_problem")

    # 3. Add deterministic conditional edges
    builder.add_conditional_edges(
        "fetch_problem",
        route_after_fetch,
        {
            "generate_solutions": "generate_solutions",
            "finalize_result": "finalize_result",
        },
    )

    builder.add_conditional_edges(
        "generate_solutions",
        route_after_solutions,
        {
            "generate_tests": "generate_tests",
            "finalize_result": "finalize_result",
        },
    )

    builder.add_conditional_edges(
        "generate_tests",
        route_after_tests,
        {
            "evaluate_candidates": "evaluate_candidates",
            "finalize_result": "finalize_result",
        },
    )

    builder.add_conditional_edges(
        "evaluate_candidates",
        route_after_evaluation,
        {
            "analyze_failure": "analyze_failure",
            "finalize_result": "finalize_result",
        },
    )

    builder.add_conditional_edges(
        "analyze_failure",
        route_after_failure_analysis,
        {
            "reflect_and_repair": "reflect_and_repair",
            "finalize_result": "finalize_result",
        },
    )

    # 4. Repair loop conditional edge (cycles back to evaluate_candidates)
    builder.add_conditional_edges(
        "reflect_and_repair",
        route_after_reflect_and_repair,
        {
            "evaluate_candidates": "evaluate_candidates",
            "finalize_result": "finalize_result",
        },
    )

    # 5. Terminal edge
    builder.add_edge("finalize_result", END)

    return builder.compile(checkpointer=cp)


def solve_problem(
    problem_id: int,
    max_repair_attempts: int = 3,
    workflow: CompiledStateGraph | None = None,
    thread_id: str | None = None,
    **kwargs: Any,
) -> LeetForgeState:
    """Convenience helper to solve a problem end-to-end via the compiled LangGraph workflow.

    Args:
        problem_id: Numeric LeetCode problem ID.
        max_repair_attempts: Maximum permitted self-repair iterations.
        workflow: Optional pre-compiled workflow instance.
        thread_id: Optional checkpoint thread identifier.
        **kwargs: Arguments forwarded to create_leetforge_workflow if workflow is None.

    Returns:
        LeetForgeState: Terminal workflow state containing problem, solutions, evaluation, and repair history.
    """
    wf = workflow or create_leetforge_workflow(max_repair_attempts=max_repair_attempts, **kwargs)
    initial_state = create_initial_state(problem_id, max_repair_attempts=max_repair_attempts)
    config: dict[str, Any] = {
        "recursion_limit": max(50, max_repair_attempts * 5 + 20),
    }
    if thread_id is not None:
        config["configurable"] = {"thread_id": thread_id}

    result = wf.invoke(initial_state, config=config)
    return result
