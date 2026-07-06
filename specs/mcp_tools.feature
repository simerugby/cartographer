Feature: Custom MCP server (D2) — the agent's grounding/why tools
  Cartographer exposes its citation/why engine as MCP tools the ADK agent acts across:
  list_symbols, get_source_span, verify_claim, git_blame_why. The tools are deterministic
  (no LLM, no network) and REFUSE rather than fabricate. The FastMCP server registers exactly
  these tools and serves them over the MCP protocol.

  Scenario: get_source_span resolves a real symbol and refuses an unknown one
    Given the MCP tools
    When I call get_source_span for "release_local" in "src/werkzeug/local.py"
    Then it returns a grounded citation "src/werkzeug/local.py:23-32"
    And calling get_source_span for a symbol with no static source refuses without a citation

  Scenario: verify_claim rejects a fabricated token and accepts a grounded one
    Given the MCP tools
    When I verify a fabricated token and a grounded token
    Then the fabricated claim is REJECTED and the grounded claim is ACCEPTED

  Scenario: git_blame_why returns the deciding thread for a decided module
    Given the MCP tools
    When I ask git_blame_why for "src/werkzeug/local.py"
    Then it reports the deciding thread 1778

  Scenario: The MCP server exposes exactly the expected tools and serves them
    Given the running FastMCP server in-process
    Then it registers the tools get_source_span, git_blame_why, verify_claim and list_symbols
    And a round-trip call to get_source_span over the MCP machinery returns a grounded citation
