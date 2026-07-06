Feature: Eval gate (D4) — the CI headline with honest denominators
  The eval gate blocks merge unless the agent's quality numbers hold. The first two metrics need NO
  LLM, so "0 fabrications" and "refusal pass^k" are unfakeable; the rest are re-runnable offline, each
  reported with its denominator "as audited on <commit>".

  Scenario: Zero fabrications are accepted by the deterministic gate
    Given the eval metrics
    Then no fabrication case is accepted

  Scenario: Every must-refuse case rejects on every one of k runs (pass^k, k>=5)
    Given the eval metrics
    Then there are zero refusal failures across all k runs

  Scenario: Grounded cases are answered with a citation (answer-coverage, no false refusals)
    Given the eval metrics
    Then every grounded case is cited

  Scenario: The labeled gap set scores perfect precision and recall
    Given the eval metrics
    Then gap precision and recall are both 1.0

  Scenario: The agent answers and refuses the demo questions correctly (cached, offline)
    Given the eval metrics
    Then every pipeline case is correct

  Scenario: The eval gate passes overall
    Given the eval metrics
    Then the gate passes
