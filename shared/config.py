"""Cross-platform configuration loading for the local playlist scripts.

Values come from (highest precedence first): the shell environment, the
user-edited ``.env`` file and the ``.env.memory`` / ``.env.gateway`` files
written by Terraform. Using files instead of ``export``/``$env:`` keeps every
command identical on Windows, macOS and Linux.
"""

import os
import sys
from pathlib import Path

import boto3
from botocore.exceptions import ProfileNotFound
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
GENERATED_FILES = (".env.memory", ".env.gateway")


class ConfigError(RuntimeError):
    """A missing or inconsistent local setting, reported without a traceback."""


def _apply(values: dict) -> None:
    for key, value in values.items():
        if value:
            os.environ.setdefault(key, value)


def load() -> None:
    # Windows consoles and redirected output may not be UTF-8; never crash on model output.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    _apply(dotenv_values(ROOT / ".env"))
    for name in GENERATED_FILES:
        path = ROOT / name
        if not path.exists():
            continue
        values = dotenv_values(path)
        expected = values.get("AWS_REGION")
        if expected and expected != region():
            raise ConfigError(
                f"{name} was created in {expected}, but the current Region is {region()}. "
                "Use the same AWS profile/Region for Terraform, the AgentCore CLI and Python."
            )
        _apply(values)


def require(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(
            f"{name} is not set. Add it to .env or complete the episode's setup step (see setup.md)."
        )
    return value


def region() -> str:
    try:
        value = os.environ.get("AWS_REGION") or boto3.session.Session().region_name
    except ProfileNotFound as error:
        raise ConfigError(f"{error}. Check AWS_PROFILE (see setup.md).") from error
    if not value:
        raise ConfigError(
            "No AWS Region configured. Run: aws configure set region <region> --profile <profile>"
        )
    return value
