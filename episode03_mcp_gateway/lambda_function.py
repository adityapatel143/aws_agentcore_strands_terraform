"""Read-only sample catalog for an AgentCore Gateway Lambda target."""

CATALOG = {
    "runtime": "Runtime hosts and scales agent workloads in isolated sessions.",
    "memory": "Memory stores conversation events and can extract long-term records.",
    "gateway": "Gateway exposes managed, governed connectivity to agent tools.",
    "harness": "Harness provides a managed agent orchestration environment.",
    "observability": "Observability helps inspect agent traces, logs, and metrics.",
}


def lambda_handler(event, context):
    tool_name = context.client_context.custom["bedrockAgentCoreToolName"]
    if tool_name.split("___", 1)[-1] != "lookup_topic":
        raise ValueError(f"Unknown tool: {tool_name}")
    topic = event.get("topic")
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("topic must be a non-empty string")
    normalized = topic.strip().lower()
    return {"topic": normalized, "description": CATALOG.get(normalized, "Topic not found.")}
