"""Executable spec for the LLM provider seam (binds specs/llm_seam.feature via pytest-bdd)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # cartographer/ on path
from agent.llm import CachedProvider, CacheMiss, _extract_json, cache_key, get_provider  # noqa: E402

scenarios("../specs/llm_seam.feature")

SEEDED_PROMPT = "why does werkzeug.local use ContextVars instead of thread-locals?"
SEEDED_ANSWER = "Because async tasks share a thread; ContextVars isolate per-task state (PR #1778)."


@pytest.fixture
def bag() -> dict:
    return {}


@given(parsers.parse('a cached provider seeded with an answer for model "{model}"'))
def _seed(bag, model):
    bag["model"] = model
    bag["prompt"] = SEEDED_PROMPT
    bag["provider"] = CachedProvider({cache_key(model, SEEDED_PROMPT): SEEDED_ANSWER})


@when("I generate with that model and the seeded prompt")
def _gen(bag):
    bag["result"] = bag["provider"].generate(bag["model"], bag["prompt"])


@then("I get the pre-baked answer back")
def _check(bag):
    assert bag["result"] == SEEDED_ANSWER


@given("a cached provider seeded with no answers")
def _empty(bag):
    bag["provider"] = CachedProvider({})


@when("I generate for an unknown prompt")
def _gen_unknown(bag):
    try:
        bag["provider"].generate("gemini-2.5-pro", "no answer was ever seeded for this prompt")
        bag["error"] = None
    except CacheMiss as e:
        bag["error"] = e


@then("it raises a cache-miss error")
def _check_miss(bag):
    assert isinstance(bag["error"], CacheMiss)


@given("the default configuration")
def _default(bag):
    bag["provider"] = get_provider()  # default mode == cached


@then("the selected provider is the cached provider")
def _check_default(bag):
    assert isinstance(bag["provider"], CachedProvider)


@given("a model and a prompt")
def _mp(bag):
    bag["model"], bag["prompt"] = "gemini-2.5-pro", "why X not Y?"


@then("the same model and prompt map to the same cache key")
def _same(bag):
    assert cache_key(bag["model"], bag["prompt"]) == cache_key(bag["model"], bag["prompt"])


@then("a different prompt maps to a different cache key")
def _diff(bag):
    assert cache_key(bag["model"], bag["prompt"]) != cache_key(bag["model"], bag["prompt"] + " (other)")


# --- _extract_json: live Gemini sometimes wraps JSON in a ```json fence or trailing prose. The
#     defensive unwrapper must recover a json.loads-able object so the draft/explain never "malforms". ---
import json  # noqa: E402


@pytest.mark.parametrize(
    "raw",
    [
        '{"a": 1, "b": "x"}',                                  # already clean
        '```json\n{"a": 1, "b": "x"}\n```',                    # fenced with language
        '```\n{"a": 1, "b": "x"}\n```',                        # fenced, no language
        'Sure, here is the JSON:\n{"a": 1, "b": "x"}\nDone.',  # prose around the object
        '{"a": 1, "b": "x"}\nNote: done.',                     # clean start, TRAILING prose
        '   {"a": 1, "b": "x"}   ',                            # surrounding whitespace
    ],
)
def test_extract_json_recovers_a_loadable_object(raw):
    assert json.loads(_extract_json(raw)) == {"a": 1, "b": "x"}


def test_extract_json_passes_through_when_no_object():
    # No JSON object present -> returns the (stripped) text unchanged; the caller's json.loads still
    # raises, so a truly malformed response still degrades gracefully (it is not silently "fixed").
    assert _extract_json("no json here") == "no json here"
