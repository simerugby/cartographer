Feature: Grounding/citation engine over Werkzeug (the 13/13 gate, wired to real source)
  The AST indexer is the source of truth for citation spans. Over the pinned Werkzeug fixture it
  resolves real file:line ranges; get_source_span returns the cited code; the deterministic gate
  verifies a claim's tokens against the span (authoritative for rejection); git_blame_why ties a
  module to its deciding PR/issue thread. Anything not in real static source — e.g. the routing
  bytecode URL builder's runtime-generated code — REFUSES rather than fabricating a line.

  Scenario: A real Werkzeug symbol resolves to a correct file:line citation
    Given the Werkzeug source index
    When I look up the symbol "release_local" in "src/werkzeug/local.py"
    Then I get a citation whose start line really defines that symbol

  Scenario: A fabricated token is rejected by the deterministic gate
    Given the Werkzeug source index
    When I verify a claim citing a token that no code in the span uses
    Then the gate REJECTS it

  Scenario: A grounded token is accepted by the deterministic gate
    Given the Werkzeug source index
    When I verify a claim whose evidence really appears in the cited span
    Then the gate ACCEPTS it and returns the citation

  Scenario: git_blame_why ties a module to its deciding thread
    Given the Werkzeug source index
    When I ask why "src/werkzeug/local.py" is built this way
    Then it returns the deciding thread 1778

  Scenario: A symbol with no static source REFUSES instead of fabricating
    Given the Werkzeug source index
    When I look up a symbol that has no static definition
    Then it REFUSES with no citation
