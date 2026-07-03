"""LLM client protocol and implementations.

Two clients share one tiny interface:
- AnthropicClient: real generation via the anthropic SDK.
- ScriptedClient: deterministic offline stub for tests and the --demo path.
"""

import os
import re
from typing import Protocol


class LLMClient(Protocol):
    def complete(self, prompt: str) -> str:
        """Return the model's text reply for a single prompt."""
        ...


class AnthropicClient:
    """Real client. Needs ANTHROPIC_API_KEY; model from ANTHROPIC_MODEL."""

    def __init__(self, model: str | None = None, max_tokens: int = 2048):
        # Lazy import so the module loads without the package or a key.
        import anthropic

        base_url = os.environ.get("ANTHROPIC_BASE_URL")
        kwargs = {"base_url": base_url} if base_url else {}
        self._client = anthropic.Anthropic(**kwargs)
        self._model = model or os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-8")
        self._max_tokens = max_tokens

    def complete(self, prompt: str) -> str:
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(block.text for block in msg.content if block.type == "text")


class ScriptedClient:
    # ponytail: scripted client lets the generator be tested offline; swap
    # AnthropicClient for real generation
    def __init__(self, responses: list[str]):
        self._responses = list(responses)

    def complete(self, prompt: str) -> str:
        if not self._responses:
            raise RuntimeError("ScriptedClient ran out of queued responses")
        return self._responses.pop(0)


def render_spec_for(flow: dict) -> str:
    """Deterministically compile a UserFlow into a Playwright TS spec.

    Used as the ScriptedClient's canned reply in offline demo/tests, so the
    offline path exercises the exact same extract-and-validate pipeline as
    real model output. Supports the three step verbs the samples use.
    """
    lines = [f"  await page.goto('{flow['target_url']}');"]
    for step in flow["steps"]:
        m = re.fullmatch(r"fill (\S+) with (.+)", step)
        if m:
            lines.append(f"  await page.fill('{m.group(1)}', '{m.group(2)}');")
            continue
        m = re.fullmatch(r"click (.+)", step)
        if m:
            lines.append(f"  await page.click('{m.group(1)}');")
            continue
        m = re.fullmatch(r"expect url contains (\S+)", step)
        if m:
            pattern = re.escape(m.group(1)).replace("/", "\\/")
            lines.append(f"  await expect(page).toHaveURL(/{pattern}/);")
            continue
        raise ValueError(f"unsupported step in offline renderer: {step!r}")
    body = "\n".join(lines)
    return (
        "```typescript\n"
        "import { test, expect } from '@playwright/test';\n"
        "\n"
        f"test('{flow['name']}', async ({{ page }}) => {{\n"
        f"{body}\n"
        "});\n"
        "```"
    )
