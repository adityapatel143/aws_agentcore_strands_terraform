"""A Strands agent served on AgentCore Runtime's HTTP contract.

This file is deployed on its own (CodeZip), so it must not import ``shared``.
"""

import logging
import os
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from starlette.exceptions import HTTPException
from strands import Agent
from strands.models import BedrockModel

# Amazon Nova Pro (US geo profile). Use eu./apac. prefixes outside US Regions.
MODEL_ID = os.getenv("BEDROCK_MODEL_ID") or "us.amazon.nova-pro-v1:0"
SYSTEM_PROMPT = "You are a concise, helpful AWS learning assistant."
MAX_PROMPT_CHARS = 10_000
MAX_CACHED_SESSIONS = 50

logger = logging.getLogger("playlist.runtime")
logging.basicConfig(level=logging.INFO)

app = BedrockAgentCoreApp()
# Built once at import time so every request (and a V2 snapshot) reuses the client.
model = BedrockModel(model_id=MODEL_ID)


@dataclass
class _Session:
    agent: Agent
    lock: threading.Lock = field(default_factory=threading.Lock)


_sessions: "OrderedDict[str, _Session]" = OrderedDict()
_sessions_lock = threading.Lock()


def _new_session() -> _Session:
    return _Session(Agent(model=model, system_prompt=SYSTEM_PROMPT, callback_handler=None))


def _session_for(session_id: str | None) -> _Session:
    """Reuse one agent per Runtime session; history lives only as long as the microVM."""
    if not session_id:
        return _new_session()
    with _sessions_lock:
        session = _sessions.get(session_id)
        if session is None:
            session = _sessions[session_id] = _new_session()
            if len(_sessions) > MAX_CACHED_SESSIONS:
                _sessions.popitem(last=False)
        else:
            _sessions.move_to_end(session_id)
        return session


@app.entrypoint
def invoke(payload: dict, context) -> dict:
    prompt = payload.get("prompt") if isinstance(payload, dict) else None
    if not isinstance(prompt, str) or not prompt.strip():
        raise HTTPException(status_code=400, detail="'prompt' must be a non-empty string")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise HTTPException(status_code=400, detail=f"'prompt' exceeds {MAX_PROMPT_CHARS} characters")

    session = _session_for(getattr(context, "session_id", None))
    started = time.monotonic()
    # A Strands agent handles one request at a time; serialize calls within a session.
    with session.lock:
        response = session.agent(prompt.strip())
    logger.info("agent_invocation_succeeded duration_ms=%d", (time.monotonic() - started) * 1000)
    return {"response": str(response)}


if __name__ == "__main__":
    app.run()
