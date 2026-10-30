"""Deterministic conditional routing functions for LeetForge LangGraph workflow."""

import logging

from app.graph.state import LeetForgeState
from app.models.evaluation import VerificationVerdict

logger = logging.getLogger(__name__)


def route_after_fetch(state: LeetForgeState) -> str:
    """Route workflow based on the outcome of problem retrieval.

    Args:
        state: Current LeetForge workflow state.

    Returns:
        str: Target node identifier ('generate_solutions' or 'finalize_result').
    """
    if state.get("error") or not state.get("problem"):
        logger.info("Routing after fetch_problem: Failure detected -> finalize_result")
        return "finalize_result"
    logger.info("Routing after fetch_problem: Success -> generate_solutions")
    return "generate_solutions"


def route_after_solutions(state: LeetForgeState) -> str:
    """Route workflow based on the outcome of solution generation.

    Args:
        state: Current LeetForge workflow state.

    Returns:
        str: Target node identifier ('generate_tests' or 'finalize_result').
    """
    if state.get("error") or not state.get("solutions"):
        logger.info("Routing after generate_solutions: Failure detected -> finalize_result")
        return "finalize_result"
    logger.info("Routing after generate_solutions: Success -> generate_tests")
    return "generate_tests"


def route_after_tests(state: LeetForgeState) -> str:
    """Route workflow based on the outcome of test generation and harness contract inference.

    Args:
        state: Current LeetForge workflow state.

    Returns:
        str: Target node identifier ('evaluate_candidates' or 'finalize_result').
    """
    if state.get("error") or not state.get("test_generation"):
        logger.info("Routing after generate_tests: Failure detected -> finalize_result")
        return "finalize_result"

    test_gen = state["test_generation"]
    if not test_gen.test_cases:
        logger.info("Routing after generate_tests: No usable test cases -> finalize_result")
        return "finalize_result"

    contract = test_gen.harness_contract
    if contract and not contract.is_supported_for_execution:
        logger.info(
            "Routing after generate_tests: Unsupported execution contract (%s) -> finalize_result",
            contract.unsupported_reason,
        )
        return "finalize_result"

    logger.info("Routing after generate_tests: Success -> evaluate_candidates")
    return "evaluate_candidates"


def route_after_evaluation(state: LeetForgeState) -> str:
    """Route workflow after candidate evaluation: forward to failure analysis unless aborted.

    Args:
        state: Current LeetForge workflow state.

    Returns:
        str: Target node identifier ('analyze_failure' or 'finalize_result').
    """
    if state.get("error") or not state.get("evaluation"):
        logger.info("Routing after evaluate_candidates: Error detected -> finalize_result")
        return "finalize_result"

    evaluation = state["evaluation"]
    if evaluation.overall_verdict in (
        VerificationVerdict.UNSUPPORTED,
        VerificationVerdict.NOT_PERFORMED,
    ):
        logger.info(
            "Routing after evaluate_candidates: Verdict is %s -> finalize_result",
            evaluation.overall_verdict.value,
        )
        return "finalize_result"

    logger.info("Routing after evaluate_candidates: Evaluation complete -> analyze_failure")
    return "analyze_failure"


def route_after_failure_analysis(state: LeetForgeState) -> str:
    """Route workflow based on structured failure diagnostic and available repair budget.

    Args:
        state: Current LeetForge workflow state.

    Returns:
        str: Target node identifier ('reflect_and_repair' or 'finalize_result').
    """
    if state.get("error"):
        logger.info("Routing after analyze_failure: Error in state -> finalize_result")
        return "finalize_result"

    repair_status = state.get("repair_status", "not_needed")
    diag = state.get("failure_diagnostic")

    if repair_status == "in_progress" and diag and diag.is_repairable:
        logger.info(
            "Routing after analyze_failure: Repairable failure (%s) -> reflect_and_repair",
            diag.failure_type.value,
        )
        return "reflect_and_repair"

    logger.info(
        "Routing after analyze_failure: Non-repairable status '%s' -> finalize_result",
        repair_status,
    )
    return "finalize_result"


def route_after_reflect_and_repair(state: LeetForgeState) -> str:
    """Route workflow after reflection agent execution: re-evaluate or finalize.

    Args:
        state: Current LeetForge workflow state.

    Returns:
        str: Target node identifier ('evaluate_candidates' or 'finalize_result').
    """
    if state.get("error"):
        logger.info("Routing after reflect_and_repair: Error in state -> finalize_result")
        return "finalize_result"

    repair_status = state.get("repair_status", "not_needed")
    if repair_status == "in_progress":
        logger.info("Routing after reflect_and_repair: Valid repair generated -> re-evaluating in evaluate_candidates")
        return "evaluate_candidates"

    logger.info("Routing after reflect_and_repair: Generation failed or halted -> finalize_result")
    return "finalize_result"
