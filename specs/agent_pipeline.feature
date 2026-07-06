Feature: Answer/refuse pipeline — grounded answers and honest refusals (offline, cached)
  Cartographer answers a "why" with an exact file:line citation AND the deciding PR/issue thread
  when the claim is grounded, and REFUSES into a bus-factor gap when the deterministic gate cannot
  prove it from source. The verdict is ALWAYS the gate, never the LLM, so this holds on the cached
  demo path (no live spend on the judged path).

  Scenario: A grounded "why" is answered with a citation and the deciding thread
    Given the answer pipeline on the cached demo path
    When I ask why werkzeug.local uses ContextVars instead of thread-locals
    Then it answers with citation "src/werkzeug/local.py:35-103" and the deciding thread 1778

  Scenario: An unprovable "why" refuses into a gap instead of fabricating
    Given the answer pipeline on the cached demo path
    When I ask why werkzeug.local depends on Redis
    Then it refuses into a gap with no citation and a REJECT verdict

  Scenario: A draft with no evidence refuses instead of a vacuous accept
    Given the answer pipeline on the cached demo path
    When I verify a claim citing a real symbol but with no evidence tokens
    Then the verify decision is a gap with a REJECT verdict and no citation
