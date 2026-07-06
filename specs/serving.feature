Feature: Same-origin FastAPI serving (D5)
  Cartographer serves a same-origin API: /api/health, /api/ask (the pipeline's cached answer/refusal —
  NO live LLM on the judged path), /api/gaps (the bus-factor report), /api/graph (the pre-baked map),
  /api/source (cited file content for the citation-jump). The SPA is mounted last so /api routes win.

  Scenario: Health check
    Given the Cartographer API
    When I GET /api/health
    Then it returns ok

  Scenario: Asking a grounded "why" returns a cited answer
    Given the Cartographer API
    When I ask "Why does werkzeug.local use ContextVars instead of thread-local storage?"
    Then the response is an answer citing "src/werkzeug/local.py:35-103" with thread 1778

  Scenario: Asking an unprovable "why" returns a refusal and records a gap
    Given the Cartographer API
    When I ask "Why does werkzeug.local depend on Redis for storage?"
    Then the response is a gap with a REJECT verdict
    And the gap then appears in /api/gaps with a pseudonymized owner

  Scenario: Asking outside the pre-baked demo set degrades to an error, not a fabricated gap
    Given the Cartographer API
    When I ask "Why is the favicon green?"
    Then the response is an error (no crash, no live LLM, and no bus-factor gap is logged)

  Scenario: The pre-baked repo graph is served for the map
    Given the Cartographer API
    When I GET /api/graph
    Then it returns nodes for the cited modules each with a deciding thread and a risk rating

  Scenario: The cited source is served for the citation-jump code view
    Given the Cartographer API
    When I GET /api/source for "src/werkzeug/local.py"
    Then it returns the real module source text
