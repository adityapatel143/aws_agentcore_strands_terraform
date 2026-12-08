"""Invoke the managed AgentCore Harness and stream its answer.

The Harness behavior (model, tools, memory, limits) lives in harness.yaml and is
deployed with the AgentCore CLI; this client only sends messages.
"""

import argparse
import sys
import uuid

import boto3

from shared import cli, config
from shared.memory import validate_id

ERROR_EVENTS = ("runtimeClientError", "internalServerException", "validationException")


def print_stream(events) -> None:
    last_stop = None
    for event in events:
        for key in ERROR_EVENTS:
            if key in event:
                raise RuntimeError(f"{key}: {event[key].get('message', 'Harness error')}")
        if "contentBlockDelta" in event:
            text = event["contentBlockDelta"].get("delta", {}).get("text")
            if text:
                print(text, end="", flush=True)
        if "messageStop" in event:
            last_stop = event["messageStop"].get("stopReason")
    print()
    if last_stop != "end_turn":
        raise RuntimeError(f"Harness did not finish normally (stop reason: {last_stop!r})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", required=True, help="demo user ID; scopes Harness memory")
    parser.add_argument("--session", help="session ID to continue (printed by the first call)")
    parser.add_argument("--prompt", required=True)
    args = parser.parse_args()
    if not args.prompt.strip():
        parser.error("--prompt must not be empty")
    validate_id("actor", args.actor)
    session_id = args.session or str(uuid.uuid4())
    if len(session_id) < 33:
        parser.error("--session must be at least 33 characters (use the printed UUID)")

    config.load()
    client = boto3.client("bedrock-agentcore", region_name=config.region())
    print(f"session: {session_id}", file=sys.stderr)
    response = client.invoke_harness(
        harnessArn=config.require("HARNESS_ARN"),
        runtimeSessionId=session_id,
        actorId=args.actor,
        messages=[{"role": "user", "content": [{"text": args.prompt.strip()}]}],
    )
    print_stream(response["stream"])


if __name__ == "__main__":
    cli.run(main)
