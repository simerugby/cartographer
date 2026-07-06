"""Executable spec for the ADK Workflow graph (binds specs/agent_graph.feature). Construction-only, offline.

Verifies the course-native ADK structure is real (LlmAgent output_schema, the verifier @node, routed
edges, chain helper). Live execution is the credentialed Runner path (build_app); the offline executable
engine is agent/pipeline.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from google.adk.workflow._function_node import FunctionNode
from pytest_bdd import given, scenarios, then

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.graph import (  # noqa: E402
    DraftClaim, Inquiry, build_workflow, chain, classify, draft, verify,
)

scenarios("../specs/agent_graph.feature")


@pytest.fixture
def wf():
    return build_workflow()


@given("the Cartographer workflow")
def _given_wf():
    """Bound to the `wf` fixture used by the Then steps."""


@given("two workflow nodes")
def _given_nodes():
    """The chain scenario uses the imported nodes directly."""


@then("the classify step is an LlmAgent whose output_schema is the Inquiry model")
def _classify_schema():
    from google.adk.agents import LlmAgent
    assert isinstance(classify, LlmAgent)
    assert classify.output_schema is Inquiry


@then("the draft step is an LlmAgent whose output_schema is the DraftClaim model")
def _draft_schema():
    from google.adk.agents import LlmAgent
    assert isinstance(draft, LlmAgent)
    assert draft.output_schema is DraftClaim


@then("the verifier is a FunctionNode")
def _verifier_is_node():
    assert isinstance(verify, FunctionNode)


@then('the graph has routed edges for "answer" and "gap"')
def _routed(wf):
    routes = {e.route for e in wf.edges if e.route}
    assert {"answer", "gap"} <= routes


@then('the workflow is named "cartographer" and has edges from START through classify, route, retrieve, '
      "draft and verify")
def _shape(wf):
    assert wf.name == "cartographer"
    routes = {e.route for e in wf.edges if e.route}
    # three-way outcome: verify->answer routes into thread_join, which splits documented|undocumented.
    assert {"proceed", "unanswerable", "answer", "documented", "undocumented", "gap"} <= routes
    # 4 sequential (START->classify->route_inquiry, retrieve->draft->verify) + 6 routed = 10
    assert len(wf.edges) == 10


@then("chain of the two yields a single edge from the first to the second")
def _chain():
    edges = chain(verify, draft)
    assert len(edges) == 1
    assert edges[0].from_node is verify and edges[0].to_node is draft
