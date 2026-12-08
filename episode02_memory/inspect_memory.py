"""List the long-term memory records extracted for one actor."""

import argparse

import boto3

from shared import cli, config
from shared.memory import FACTS_NAMESPACE, validate_id


def list_records(client, memory_id: str, namespace_path: str, limit: int = 20) -> list[dict]:
    records: list[dict] = []
    paginator = client.get_paginator("list_memory_records")
    for page in paginator.paginate(memoryId=memory_id, namespacePath=namespace_path):
        records.extend(page.get("memoryRecordSummaries", []))
        if len(records) >= limit:
            break
    return records[:limit]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", required=True)
    args = parser.parse_args()
    actor = validate_id("actor", args.actor)

    config.load()
    client = boto3.client("bedrock-agentcore", region_name=config.region())
    memory_id = config.require("AGENTCORE_MEMORY_ID")
    for label, path in (
        ("Facts", FACTS_NAMESPACE.format(actor=actor)),
        ("Session summaries", f"/summaries/{actor}/"),
    ):
        records = list_records(client, memory_id, path)
        print(f"\n{label} ({path}): {len(records)} record(s)")
        for record in records:
            text = record.get("content", {}).get("text", "").strip()
            print(f"  - {text[:300]}")
    print("\nExtraction is asynchronous; if nothing is listed yet, wait a minute and retry.")


if __name__ == "__main__":
    cli.run(main)
