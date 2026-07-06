Feature: Bus-factor gap report + compounding memory (D3)
  A refusal becomes a ranked bus-factor gap: the verifier's verdict + the module's PSEUDONYMIZED
  sole-keeper + last-touched + a risk rating. Gaps persist across sessions — a "why" refused in one
  session is already flagged in the next (compounding memory).

  Scenario: A refusal becomes a gap row with a pseudonymized owner and a risk rating
    Given a refused "why" about werkzeug.local (cached)
    When I build the gap row
    Then it records the verifier's reason, a pseudonymized sole-keeper, and a 1-3 risk rating

  Scenario: A grounded answer is not a gap
    Given a grounded "why" about werkzeug.local (cached)
    When I build the gap row
    Then there is no gap row

  Scenario: A refusal with no owner data is not a credible gap (single-owner condition)
    Given a refused "why" with no module ownership data
    When I build the gap row
    Then there is no gap row

  Scenario: Gaps rank by bus-factor risk (highest concentration first)
    Given gap rows for several modules
    When I rank them
    Then the highest-concentration module comes first

  Scenario: Memory compounds across sessions
    Given a gap recorded in a first session store
    When a second session opens the same store
    Then the gap is already known and appears in the report
