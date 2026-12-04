# 0023: API versioning and deprecation policy

- Status: Accepted
- Date: 2026-12-04
- Amends: 0011

## Context and problem statement

0011 serves the REST API under `/v1`, diffs the committed OpenAPI document with oasdiff, and ships a breaking contract change with a deprecation notice and an old-to-new key mapping, answered with a 301 and a `Deprecation` header (DESIGN.md section 5.7). It states no support window, no header format, no removal signal, no notice link and no contract history for users. API guidelines disagree on where a version belongs, so it has to be stated (`research/20261204-platform-engineering-best-practices#G-16`). How are API versions and deprecations signalled, and how long is old behaviour served?

## Decision drivers

- Backtests, notebooks and agents (through `k2e-mcp`) need predictable notice before anything they call changes or disappears.
- Standard, machine-readable signals: `Deprecation` is RFC 9745 (Proposed Standard), `Sunset` is RFC 8594 (informational).
- One operator, so few versions served at once.
- CI can enforce the policy.
- Consistent with contract semver and the one-contract-version rule (0006, DESIGN.md section 5.7).

## Considered options

1. Path versioning with a fixed support window and standard deprecation headers.
2. Header or date-based versioning (as GitHub does, serving old versions for 24 months), with the same headers.
3. No stated policy: a breaking change ships with a notice only (0011 as written).

## Decision outcome

Chosen: option 1, because it is the easiest to see, cache and route behind CloudFront, and a fixed window gives clients a date to plan against.

- The major version is in the path (`/v1`). Minor and patch releases are additive and keep the path. A new major ships as a new path beside the old one.
- A superseded major version stays served for 12 months after its successor ships.
- Every response from a deprecated version or endpoint carries `Deprecation: @<epoch seconds>` (RFC 9745) and `Link: <notice URL>; rel="deprecation"`, where the notice is a catalog page. When removal is scheduled, responses also carry `Sunset: <HTTP-date>` (RFC 8594, informational). After removal the endpoint returns 410 Gone with an RFC 9457 problem naming the replacement and the notice.
- A response field or parameter is deprecated in a minor release (marked `deprecated` in OpenAPI) before it is removed in a major.
- Old series keys under a contract `key_mapping` follow the same policy: a request for an old key gets a 301 to the new key with `Deprecation` and `Link`, plus `Sunset` once removal is scheduled, and 410 once the 12-month window after the mapping's contract version has passed. Rows stored under old keys are not changed.
- v1 still serves one version of each contract (0006, 0011); only old series keys get a window.
- The catalog shows each dataset's contract version history (version, date, change class, summary), built from `k2e contracts diff` between consecutive versions.
- oasdiff in CI blocks undeclared breaking changes. A declared one (a new major path, or a removal whose window has passed) is stated in the PR and, as a breaking API change, needs the owner's approval first (CLAUDE.md "Ask before").

The life of a version, endpoint or old series key:

```mermaid
stateDiagram-v2
  [*] --> Served
  Served --> Deprecated : successor ships, or key_mapping added
  Deprecated : Deprecation and Link headers
  Deprecated : old series keys get a 301 to the new key
  Deprecated --> SunsetScheduled : removal scheduled
  SunsetScheduled : adds a Sunset header
  SunsetScheduled --> Removed : 12 months after the successor or mapping
  Removed : 410 Gone with an RFC 9457 problem
  Removed --> [*]
```

Option 2 keeps URLs stable, but a version that lives in a header is harder to see in logs and shared links, and every cache key must include it. Option 3 gives clients no date to plan against and leaves removal behaviour undefined.

## Consequences

Good:
- Clients get machine-readable notice, a link to read, and a fixed 12-month window.
- Old series keys keep working through the window, so a key change no longer breaks clients at once.
- Contract history is visible to users, not only to reviewers.

Bad:
- During a window two major versions are served, tested and monitored, which costs one operator real time.
- 12 months is half GitHub's window; clients that update rarely may miss it.
- After the window, an old key returns 410 even for as-of queries, so long-lived scripts must switch to the new key.
- `Sunset` is informational, so clients may ignore it.
