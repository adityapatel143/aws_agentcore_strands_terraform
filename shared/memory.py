"""Strands session manager for a user-scoped AgentCore Memory."""

import re

from bedrock_agentcore.memory.integrations.strands.config import (
    AgentCoreMemoryConfig,
    RetrievalConfig,
)
from bedrock_agentcore.memory.integrations.strands.session_manager import (
    AgentCoreMemorySessionManager,
)

from shared import config

# Must match the namespace templates in infra/memory/main.tf.
FACTS_NAMESPACE = "/users/{actor}/facts/"
SUMMARY_NAMESPACE = "/summaries/{actor}/{session}/"

_ID_PATTERN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,99}")


def validate_id(label: str, value: str) -> str:
    # Rejecting "/" prevents one actor's ID from addressing another actor's namespace.
    if not _ID_PATTERN.fullmatch(value):
        raise ValueError(f"{label} must be 1-100 letters, digits, '_' or '-'")
    return value


def memory_session(actor_id: str, session_id: str) -> AgentCoreMemorySessionManager:
    validate_id("actor", actor_id)
    validate_id("session", session_id)
    retrieval = {
        FACTS_NAMESPACE.format(actor=actor_id): RetrievalConfig(top_k=5, relevance_score=0.3),
        SUMMARY_NAMESPACE.format(actor=actor_id, session=session_id): RetrievalConfig(
            top_k=3, relevance_score=0.3
        ),
    }
    return AgentCoreMemorySessionManager(
        AgentCoreMemoryConfig(
            memory_id=config.require("AGENTCORE_MEMORY_ID"),
            actor_id=actor_id,
            session_id=session_id,
            retrieval_config=retrieval,
        ),
        config.region(),
    )
