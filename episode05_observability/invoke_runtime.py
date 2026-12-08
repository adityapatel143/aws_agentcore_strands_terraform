"""Invoke the Episode 1 Runtime repeatedly and report client-side latency.

Repeating calls in one session shows the cold start (first call) versus warm
calls, which you can then correlate with traces in CloudWatch.
"""

import argparse
import json
import statistics
import sys
import time
import uuid

import boto3

from shared import cli, config


def invoke_once(client, runtime_arn: str, session_id: str, prompt: str) -> tuple[dict, int]:
    started = time.monotonic()
    result = client.invoke_agent_runtime(
        agentRuntimeArn=runtime_arn,
        runtimeSessionId=session_id,
        qualifier="DEFAULT",
        contentType="application/json",
        accept="application/json",
        payload=json.dumps({"prompt": prompt}).encode("utf-8"),
    )
    body = json.loads(result["response"].read())
    return body, round((time.monotonic() - started) * 1000)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--repeat", type=int, default=1, help="calls in the same session (1-10)")
    parser.add_argument("--session", help="reuse a session ID (at least 33 characters)")
    args = parser.parse_args()
    if not args.prompt.strip():
        parser.error("--prompt must not be empty")
    if not 1 <= args.repeat <= 10:
        parser.error("--repeat must be between 1 and 10")
    session_id = args.session or str(uuid.uuid4())
    if len(session_id) < 33:
        parser.error("--session must be at least 33 characters")

    config.load()
    client = boto3.client("bedrock-agentcore", region_name=config.region())
    runtime_arn = config.require("RUNTIME_ARN")
    latencies = []
    for call in range(1, args.repeat + 1):
        body, elapsed_ms = invoke_once(client, runtime_arn, session_id, args.prompt.strip())
        latencies.append(elapsed_ms)
        print(f"call {call}: {elapsed_ms} ms", file=sys.stderr)
        print(json.dumps(body, indent=2, ensure_ascii=False))
    summary = {"session_id": session_id, "calls": len(latencies), "client_ms": latencies}
    if len(latencies) > 1:
        summary["warm_median_ms"] = statistics.median(latencies[1:])
    print(json.dumps(summary), file=sys.stderr)


if __name__ == "__main__":
    cli.run(main)
