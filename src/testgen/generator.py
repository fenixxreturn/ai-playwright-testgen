"""Turn a UserFlow spec into a validated Playwright TypeScript test."""

import json
import pathlib
import re

from .llm import LLMClient


class TestGenError(Exception):
    """Raised when the model reply is not a valid Playwright test."""

    __test__ = False  # name starts with Test; keep pytest from collecting it


PROMPT_TEMPLATE = """\
You write Playwright tests in TypeScript.

Convert this user flow into a single Playwright test file:

Flow name: {name}
Target URL: {target_url}
Steps, in order:
{steps}

Requirements:
- Start with: import {{ test, expect }} from '@playwright/test';
- One test() call named after the flow.
- await page.goto() to the target URL first, then encode each step in order.
- Use the selectors exactly as given.
- Reply with ONLY the test file inside one ```typescript code block.
"""


def build_prompt(flow: dict) -> str:
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(flow["steps"], 1))
    return PROMPT_TEMPLATE.format(
        name=flow["name"], target_url=flow["target_url"], steps=steps
    )


def extract_code(reply: str) -> str:
    """Pull the code out of a fenced block; fall back to the raw reply."""
    m = re.search(r"```(?:\w+)?\n(.*?)```", reply, re.DOTALL)
    return (m.group(1) if m else reply).strip() + "\n"


def validate(code: str) -> None:
    if "import { test, expect }" not in code:
        raise TestGenError("missing Playwright import { test, expect }")
    if "test(" not in code:
        raise TestGenError("missing a test( call")
    for open_ch, close_ch in ("{}", "()"):
        depth = 0
        for ch in code:
            if ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth < 0:
                    raise TestGenError(f"unbalanced {open_ch}{close_ch}")
        if depth != 0:
            raise TestGenError(f"unbalanced {open_ch}{close_ch}")


def generate_test(flow: dict, client: LLMClient) -> str:
    reply = client.complete(build_prompt(flow))
    code = extract_code(reply)
    validate(code)
    return code


def write_test(flow: dict, client: LLMClient, out_path: str) -> pathlib.Path:
    path = pathlib.Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(generate_test(flow, client))
    return path


def load_flow(path: str) -> dict:
    return json.loads(pathlib.Path(path).read_text())
