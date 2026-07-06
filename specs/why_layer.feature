Feature: Git-"why" layer — decision-vs-chore grounding (reproduces GATE B)
  Rationale lives in the PR/issue THREAD, not the commit message. A "why" is grounded only when
  the thread substantively states it: at least two distinct rationale markers AND the change is
  not a mechanical chore by title. Chores REFUSE and become bus-factor gaps. The golden set is
  captured offline (committed JSON) at the pinned Werkzeug 3.1.8 SHA so the build is network-free.

  Scenario: The golden decision threads are recognized as design decisions
    Given the captured Werkzeug golden threads
    Then the decision threads each carry at least two rationale markers and are judged decisions

  Scenario: The chore is refused — the negative case
    Given the captured Werkzeug golden threads
    Then the chore PR is not a decision and is flagged a chore by its title

  Scenario: The deterministic screen reproduces GATE B exactly
    Given the captured Werkzeug golden threads
    Then every thread's recomputed verdict matches its ground-truth label

  Scenario: Cited Werkzeug sources are captured at the pinned SHA for offline citation
    Given the captured Werkzeug sources
    Then each cited module is present with non-empty source at the pinned SHA
