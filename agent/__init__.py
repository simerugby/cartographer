"""Cartographer agent package — ADK Workflow agent, provider seam, verifier node.

The grounding verifier is a `@node` (course-faithful); every LLM call goes through the
provider seam in `llm.py` (cached hot path | live Vertex). Locked config in `config.py`.
"""
