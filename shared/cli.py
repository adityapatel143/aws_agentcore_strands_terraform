"""Small command-line helpers shared by the local episode scripts."""

import sys
from collections.abc import Callable

from shared.config import ConfigError


def chat(ask: Callable[[str], object], prompt: str | None) -> None:
    """Answer one prompt, or start an interactive chat when no prompt is given."""
    if prompt is not None:
        if not prompt.strip():
            raise SystemExit("error: --prompt must not be empty")
        print(ask(prompt.strip()))
        return

    print("Interactive chat. Type 'exit' or press Ctrl+C to quit.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if text.lower() in {"exit", "quit"}:
            return
        if text:
            print(f"\nAgent: {ask(text)}")


def run(main: Callable[[], None]) -> None:
    """Run a script entrypoint, turning configuration problems into a short message."""
    try:
        main()
    except ConfigError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        raise SystemExit(2) from None
