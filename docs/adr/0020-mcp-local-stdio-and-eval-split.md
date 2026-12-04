# 0020: MCP as a local stdio package with split tests

- Status: Accepted
- Date: 2026-12-04
- Amends: 0011

## Context and problem statement

0011 planned a read-only MCP server over the API, with an eval suite in CI. A hosted MCP server adds a service, authentication and abuse control. LLM evals on every PR are non-deterministic and slow, and need a model API key in PR workflows. How do we ship MCP and measure it?

## Decision drivers

- No governance bypass: agents see only what the API serves, with citations.
- No hosted service to secure or pay for.
- Deterministic CI.
- A repeatable measure of agent accuracy.

## Considered options

- Delivery: a hosted remote MCP server; a local stdio package calling the public API; no MCP, agents use the OpenAPI spec.
- Testing: LLM evals in PR CI; deterministic tool tests only; deterministic tool tests in CI plus a separate scheduled eval.

## Decision outcome

Chosen: a local stdio package calling the public API, with deterministic tool tests in CI and a separate scheduled eval.

- The MCP server is a Python package in `services/mcp`, built on the MCP Python SDK (`mcp`, v2.x) and run locally over stdio. It calls the public REST API only and is never hosted.
- CI runs deterministic tool-level tests with no LLM: each tool is called with fixed arguments against the API on fixtures, asserting values, provenance and citations.
- A scheduled eval runs the golden question set in `services/mcp/evals/` with a pinned Claude model, 3 runs per question set. A numeric-tolerance grader scores each answer against the tolerance declared per question. Results are committed. Target: at least 90% of questions correct, averaged over the 3 runs, and a citation in 100% of answers. Changing the pinned model is a PR that includes before and after results.
- Signature use case 5 is verified by this eval.

```mermaid
flowchart LR
  CLIENT["MCP client on the user's machine"]
  MCP["k2e-mcp<br/>local stdio, never hosted"]
  API["Public REST API"]
  CI["PR CI<br/>deterministic tool tests, no LLM"]
  EVAL["Scheduled eval<br/>pinned Claude model, 3 runs"]
  RES["Committed results<br/>services/mcp/evals/"]
  CLIENT -->|"stdio"| MCP
  MCP -->|"HTTPS"| API
  CI -.->|"tests against the API on fixtures"| MCP
  EVAL -.->|"golden questions"| MCP
  EVAL --> RES
```

A hosted server needs authentication, rate limits and hosting for a small audience. Without MCP, agents lose tool discovery and the citation contract. LLM evals per PR make CI flaky and expose a model key to PR workflows.

## Consequences

Good:
- No hosting cost or extra attack surface; the API is the only public entry point.
- CI stays deterministic, and accuracy is tracked over time in the repo.

Bad:
- Users must install and run the package locally.
- Eval runs cost model usage and need a model key as a secret on the scheduled workflow only.
- An accuracy regression shows up on the next scheduled run, not in the PR that caused it.
