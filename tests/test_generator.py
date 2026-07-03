"""Offline unit tests. ScriptedClient only: no API key, no network, no browser."""

import json
import pathlib

import pytest

from testgen.generator import TestGenError, generate_test
from testgen.llm import ScriptedClient, render_spec_for

FLOWS_DIR = pathlib.Path(__file__).parent.parent / "flows"


def load(name: str) -> dict:
    return json.loads((FLOWS_DIR / name).read_text())


def test_happy_path_login_flow():
    flow = load("login.json")
    client = ScriptedClient([render_spec_for(flow)])
    code = generate_test(flow, client)
    assert "import { test, expect }" in code
    assert "test(" in code
    assert "#email" in code  # selector from the flow steps


def test_malformed_reply_raises():
    flow = load("login.json")
    # Model replied with prose and no test( call.
    client = ScriptedClient(["Sorry, here is a summary of your flow instead."])
    with pytest.raises(TestGenError):
        generate_test(flow, client)


def test_all_checkout_steps_appear_as_actions():
    flow = load("checkout.json")
    client = ScriptedClient([render_spec_for(flow)])
    code = generate_test(flow, client)
    assert code.count("await page.fill(") == 3
    assert code.count("await page.click(") == 2
    assert "await expect(page).toHaveURL(" in code
    for selector in ("#proceed-to-checkout", "#card-number", "#card-expiry",
                     "#card-cvc", "button[data-testid=pay-now]"):
        assert selector in code
