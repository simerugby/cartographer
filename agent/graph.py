"""Course-native ADK Workflow graph (D1): classify -> route -> retrieve -> draft -> verify -> answer|gap.

Assembles the SPEC §4 graph from REAL ADK objects: an `LlmAgent(output_schema=Inquiry)` classifier,
`@node` FunctionNodes (`route_inquiry`, `retrieve`, and the VERIFIER `verify` — the verifier IS a node),
a draft `LlmAgent(output_schema=DraftClaim)`, wired with `Edge` + a `chain()` helper (Edge.chain was
removed in 2.3.0 — decision-log D-02) in a `Workflow`. The verdict is reused from the citation engine
(`index.verify_claim`), never the LLM.

Execution: `build_app()` + an ADK Runner with Vertex creds runs it live. The offline/cached executable
engine that SERVES the demo is `agent/pipeline.py` (same logic, no live spend); this module is the
course-native ADK expression and is construction-verified in CI.

SCOPE (parity, stated honestly): this graph models the CORE verdict path —
classify -> route -> retrieve -> draft -> verify (the two-layer gate: deterministic AST gate
authoritative + advisory LLM-judge) -> answer | partial | gap. The SERVED pipeline (`pipeline.py`) is
the authoritative engine and additionally carries the `explain` route (descriptive, reconstructable) and
the `error` route (transient/live failures), plus `_SPOTLIGHT`/`_fence` injection-fencing on every
prompt. Those refinements live in the served path; this module is the readable ADK skeleton of the spec.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

from google.adk import Context
from google.adk.agents import LlmAgent
from google.adk.apps.app import App
from google.adk.workflow import Edge, Workflow, node
from google.adk.workflow import START as _START
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import config, pipeline  # noqa: E402
from agent.index import WerkzeugIndex  # noqa: E402


class Inquiry(BaseModel):
    category: Literal["architecture", "why-decision", "unanswerable"] = Field(
        description="The kind of codebase question being asked.")


class DraftClaim(BaseModel):
    answer: str = Field(description="One-sentence answer to the 'why'.")
    path: str = Field(description="Source file path to cite.")
    symbol: str = Field(description="Function/class whose span grounds the claim.")
    evidence: list[str] = Field(description="Identifier tokens the answer relies on.")


classify = LlmAgent(
    name="classify", model=config.MODEL_LITE,
    instruction="Classify the user's codebase question. Return the category.",
    output_schema=Inquiry, output_key="inquiry")

draft = LlmAgent(
    name="draft", model=config.MODEL_PRO,
    instruction=("Answer WHY the code is built this way, grounding the claim in ONE source symbol. "
                 "Return the answer, the path + symbol to cite, and the identifier tokens (evidence)."),
    output_schema=DraftClaim, output_key="draft")


@node
def route_inquiry(ctx: Context):
    """Route: an unanswerable question goes straight to a gap; everything else proceeds."""
    inquiry = ctx.state.get("inquiry") or {}
    ctx.route = "unanswerable" if inquiry.get("category") == "unanswerable" else "proceed"


def _question(ctx: Context) -> str:
    """The user's question — from state if seeded, else the Runner's user content."""
    q = ctx.state.get("question")
    if not q and getattr(ctx, "user_content", None) and ctx.user_content.parts:
        q = ctx.user_content.parts[0].text or ""
    return q or ""


@node
def retrieve(ctx: Context):
    """Deterministic retrieval of the candidate module + deciding thread (reuses the pipeline)."""
    index = WerkzeugIndex.load()
    ctx.state["retrieved"] = pipeline.retrieve(_question(ctx), index)


@node
def verify(ctx: Context):
    """THE VERIFIER NODE — the SPEC §2 TWO-LAYER verifier: (1) the deterministic AST gate decides
    answer|gap (AUTHORITATIVE, never the LLM), and (2) an ADVISORY Gemini LLM-judge that may only flag a
    concern on a gate-ACCEPTED answer — it can never change the route. The gate is the source of truth;
    the judge is a second opinion attached as advisory metadata.

    Layer 1 reuses `pipeline.verify_claim_decision`, so the empty-evidence guard (no vacuous ACCEPT) and
    the accept/refuse logic are identical to the offline engine — one source of truth.
    """
    index = WerkzeugIndex.load()
    draft = ctx.state.get("draft") or {}
    decision = pipeline.verify_claim_decision(draft, index)
    ctx.route = decision["route"]  # AUTHORITATIVE — set by the deterministic gate ALONE
    ctx.state["verdict"] = decision
    # Layer 2 (advisory): a Gemini entailment second-opinion on an ACCEPTED claim. Advisory ONLY — it
    # never touches ctx.route, and any failure is swallowed so it can never break the verdict path.
    if decision["route"] == "answer" and decision.get("citation"):
        try:
            from agent.judge import advisory_judge
            from agent.llm import get_provider
            cite = index.get_source_span(draft.get("path", ""), draft.get("symbol", ""))
            if cite is not None:
                ctx.state["judge"] = advisory_judge(
                    draft.get("answer", ""), draft.get("symbol", ""), cite.span, get_provider())
        except Exception:  # noqa: BLE001 — advisory layer must never break the authoritative verdict
            ctx.state["judge"] = None


@node
def answer_sink(ctx: Context):
    """Terminal: a grounded, cited answer."""
    return ctx.state.get("verdict")


@node
def gap_sink(ctx: Context):
    """Terminal: a refusal logged as a bus-factor gap."""
    return ctx.state.get("verdict")


@node
def thread_join(ctx: Context):
    """Split a grounded result by rationale provenance, exactly as pipeline.answer_why does: look up the
    deciding thread on the DRAFTED module's path -> documented (answer); none -> undocumented (PARTIAL)."""
    draft = ctx.state.get("draft") or {}
    thread = WerkzeugIndex.load().git_blame_why(draft["path"]) if draft.get("path") else None
    ctx.route = "documented" if thread else "undocumented"


@node
def partial_sink(ctx: Context):
    """Terminal: grounded in code at a file:line, but the rationale was never written down (PARTIAL)."""
    return ctx.state.get("verdict")


def chain(*nodes) -> list[Edge]:
    """Sequential edges a->b->c (replaces the removed Edge.chain — decision-log D-02)."""
    return [Edge(from_node=a, to_node=b) for a, b in zip(nodes, nodes[1:])]


def build_workflow() -> Workflow:
    """The course-native Cartographer Workflow (classify -> route -> retrieve -> draft -> verify -> answer|gap)."""
    return Workflow(name="cartographer", edges=[
        *chain(_START, classify, route_inquiry),
        Edge(from_node=route_inquiry, to_node=retrieve, route="proceed"),
        Edge(from_node=route_inquiry, to_node=gap_sink, route="unanswerable"),
        *chain(retrieve, draft, verify),
        Edge(from_node=verify, to_node=thread_join, route="answer"),
        Edge(from_node=thread_join, to_node=answer_sink, route="documented"),
        Edge(from_node=thread_join, to_node=partial_sink, route="undocumented"),
        Edge(from_node=verify, to_node=gap_sink, route="gap"),
    ])


def build_app() -> App:
    """Wrap the workflow as an ADK App for the live Runner path (needs Vertex creds)."""
    return App(name="cartographer", root_agent=build_workflow())
