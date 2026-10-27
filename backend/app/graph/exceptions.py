"""Graph-level exception hierarchy for LeetForge LangGraph workflow orchestration."""


class GraphError(Exception):
    """Base exception for all LangGraph orchestration errors."""


class GraphInvalidInputError(GraphError):
    """Raised when invalid or malformed input state is provided to the graph."""


class GraphRetrievalError(GraphError):
    """Raised when problem ingestion or retrieval fails fatally."""


class GraphGenerationError(GraphError):
    """Raised when solution generation fails fatally."""


class GraphTestGenerationError(GraphError):
    """Raised when test generation fails fatally without usable fallbacks."""


class GraphEvaluationError(GraphError):
    """Raised when C++ test execution or evaluation encounters infrastructure failure."""
