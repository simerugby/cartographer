Feature: Course-native ADK Workflow graph (D1)
  The agent is assembled as a real ADK Workflow: an LlmAgent(output_schema) classifier, @node routing
  and retrieval nodes, a draft LlmAgent(output_schema), and the VERIFIER AS A @node whose deterministic
  verdict routes answer|gap — wired with Edge and a chain() helper (Edge.chain was removed in ADK 2.3.0).

  Scenario: The classifier and drafter are LlmAgents with structured output schemas
    Given the Cartographer workflow
    Then the classify step is an LlmAgent whose output_schema is the Inquiry model
    And the draft step is an LlmAgent whose output_schema is the DraftClaim model

  Scenario: The verifier is a node and the graph routes answer or gap
    Given the Cartographer workflow
    Then the verifier is a FunctionNode
    And the graph has routed edges for "answer" and "gap"

  Scenario: The graph wires the course-native classify-route-retrieve-draft-verify shape from START
    Given the Cartographer workflow
    Then the workflow is named "cartographer" and has edges from START through classify, route, retrieve, draft and verify

  Scenario: The chain helper produces sequential edges (Edge.chain was removed in ADK 2.3.0)
    Given two workflow nodes
    Then chain of the two yields a single edge from the first to the second
