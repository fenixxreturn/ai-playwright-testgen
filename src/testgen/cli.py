"""CLI: python -m testgen gen --flow flows/login.json --out tests/login.spec.ts

--demo runs a fully offline scripted generation (no key, no network) so the
whole prompt -> extract -> validate pipeline can be seen working.
"""

import argparse
import sys

from .generator import generate_test, load_flow, write_test
from .llm import ScriptedClient, render_spec_for

DEMO_FLOW = {
    "name": "login",
    "target_url": "https://demo.example.com/login",
    "steps": [
        "fill #email with user@example.com",
        "fill #password with correct-horse",
        "click button[type=submit]",
        "expect url contains /dashboard",
    ],
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="testgen")
    sub = parser.add_subparsers(dest="cmd", required=True)
    gen = sub.add_parser("gen", help="generate a Playwright spec from a flow")
    gen.add_argument("--flow", help="path to a UserFlow JSON file")
    gen.add_argument("--out", help="output .spec.ts path")
    gen.add_argument(
        "--demo",
        action="store_true",
        help="offline scripted generation from a canned flow (no API key)",
    )
    args = parser.parse_args(argv)

    if args.demo:
        flow = load_flow(args.flow) if args.flow else DEMO_FLOW
        client = ScriptedClient([render_spec_for(flow)])
    else:
        if not args.flow or not args.out:
            gen.error("--flow and --out are required without --demo")
        flow = load_flow(args.flow)
        from .llm import AnthropicClient  # needs anthropic + ANTHROPIC_API_KEY

        client = AnthropicClient()

    if args.out:
        path = write_test(flow, client, args.out)
        print(f"wrote {path}")
    else:
        print(generate_test(flow, client), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
