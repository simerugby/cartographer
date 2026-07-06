Feature: LLM provider seam (denial-of-wallet + offline-testable)
  Cartographer routes every Gemini call through a provider seam. The default "cached"
  provider serves pre-baked answers with no network — this is the denial-of-wallet hot
  path (SPEC §7 / audit #9: no live LLM on the judged demo path) and the offline test
  path. The "live" provider calls Vertex Gemini only when explicitly enabled with creds.

  Scenario: Cached provider returns a pre-baked answer without any network
    Given a cached provider seeded with an answer for model "gemini-2.5-pro"
    When I generate with that model and the seeded prompt
    Then I get the pre-baked answer back

  Scenario: Cached provider refuses on a cache miss instead of fabricating
    Given a cached provider seeded with no answers
    When I generate for an unknown prompt
    Then it raises a cache-miss error

  Scenario: The default mode is cached so the judged path never spends on live LLM
    Given the default configuration
    Then the selected provider is the cached provider

  Scenario: Cache keys are deterministic per (model, prompt)
    Given a model and a prompt
    Then the same model and prompt map to the same cache key
    And a different prompt maps to a different cache key
