# 0035: Store a landed response only when it changes outside its volatile fields

- Status: Proposed
- Accepted when: the owner accepts it on its pull request
- Date: 2026-12-04
- Amends: 0015, 0017, 0018

## Context and problem statement

ADR 0017 lands every fetch at `landing/{source}/{dataset}/{sha256}.{ext}`, keyed on the SHA-256 of the exact response bytes (0018, DESIGN.md section 6.1). Every ABS Data API response differs in at least `meta.id`, which the ABS documents as changing "with every request even if you are calling the same data" (`research/20261204-sizing` C-021; `meta.prepared` differed in one live test only), so every ABS fetch stores a new full copy and landing grows with fetch frequency, not with change (finding W1-1). The sizing record estimates Labour Force at about 230 MB per full fetch (expected case, from documentation, not measured): about 1.8 TB over five years at the 6-hourly example poll, and about 0.5 TB at the daily poll the owner set in O35. Lead ruling 1 proposes that `k2e land` store a payload only when its canonical hash differs from the dataset's latest stored payload, and otherwise record the fetch as seen and unchanged. Landing is the audit trail and cannot be rebuilt (DESIGN.md section 11.5), so a wrong "unchanged" would lose a release for good. How should `k2e land` stop storing repeated content without weakening the evidence landing exists to keep?

## Decision drivers

- Evidence: landing keeps what each publisher returned, immutably (0017). The exact bytes of every response stay recoverable and checkable against their SHA-256.
- No silent loss: a fault in the comparison, or a field that varies without being declared, may cost storage but must never discard a change. Any doubt stores.
- Invariants 1 and 5 (DESIGN.md section 6.5): re-ingesting identical content is a no-op, and a rebuild from landing plus the fetch log reproduces the current slice, including after a contract change that reads fields today's contract ignores (reconform, 0013).
- Freshness and capture-gap detection need one manifest per fetch (DESIGN.md section 7.4).
- Capture starts in M1 with S3 only, before any parser or Postgres exists (0017; PLAN M1, out of scope).
- Storage grows with content change, not with fetch frequency; the owner's position is at most one ABS fetch a day (O35).
- Few moving parts: no new dependency (CLAUDE.md rule 9), no new store, no mutable object in the locked bucket.

## Considered options

1. (a) Keep as designed: raw-hash keys, every fetch stored, 6-hourly fallback poll.
2. (b) Daily ABS poll only (O35), every fetch stored.
3. (c) Daily poll plus store on change: store a response only when a hash that ignores per-request fields differs from the latest stored response; otherwise write only the manifest (lead ruling 1).
4. (d) Option 3 plus a full copy at least once a month per request, as a bounded safety net.
5. (e) Probe first: bring `k2e probe` forward from M4.3 to M1 and fetch in full only when it reports likely new content.
6. (f) Store every fetch as a compressed binary delta against the latest stored response.

## Decision outcome

Chosen: option 3 with O35's daily poll, in a lossless byte-level form that differs from lead ruling 1 in what it hashes and what it records. It meets every driver: a seen fetch's exact bytes are rebuilt from its manifest and one stored blob, by putting recorded values back at recorded byte offsets with no parser, and checked against the fetch's own SHA-256 before the store is skipped, so nothing is lost and any doubt stores; and landing grows with releases, to about 40 GB in five years for every v1 and v1.1 input instead of about 2.5 TB (estimate).

- **Daily ABS poll.** Every ABS dataset contract sets `fallback_poll: "0 2 * * *"` (O35): 02:00 UTC is 30 minutes after an 11:30 release in Canberra standard time and 90 minutes after one in daylight time (the release time in DESIGN.md section 5.5's example calendar; M4.2 confirms it). Until calendars exist (M4), an `observed` `vintage_from` on a release day is then within about 1.5 hours of the release, plus GitHub scheduling delay, rather than up to a day. The hourly capture workflow is unchanged.
- **Body as landed.** Every hash, length, offset and span in this ADR is over the response body as `k2e land` stores it: the bytes after transfer decoding (the HTTP client removes chunked framing, which is not part of the response), with no content coding removed. `k2e land` asks for the identity encoding (`Accept-Encoding: identity`), so the landed body is the publisher's uncompressed representation, byte for byte; the size estimates below already assume uncompressed bytes. A publisher that sends a content-encoded body anyway (`Content-Encoding: gzip`, for example) has it landed as received, and the manifest keeps its `Content-Encoding` header (the landing header allowlist must include it). The finder locates no volatile field in compressed bytes, so such a response has no stable form and is stored on every fetch, unless its compressed bytes repeat exactly. That costs storage, never bytes, and the stored and seen counts show it (To measure, item 6).
- **Stable form.** A form lists, for one response format, its volatile fields: values that change on every request while the content does not. SDMX-JSON data and structure messages: `meta.id` and `meta.prepared`. Every other format captured from M1 (RBA CSV, APRA XLSX): none, until measurement shows otherwise. The forms are pure code in `k2e-core`, each with a finder that locates every volatile value in a response as a byte span: its offset from the start of the body as landed (0018) and its length, covering the value's bytes exactly as they appear (for a JSON string, its quotes and any escapes included). Each archetype only names the form of each format it requests, so neither landing nor its read path depends on an adapter. The stable form of a response is its exact bytes cut at those spans: the segments between them, in order. `stable_hash` is `{form}:{hex}`, the SHA-256 over the form id and each segment's length and bytes, where `{form}` names the format and the version of its list and finder (for example `sdmx-json.1`). Nothing is reordered, decoded or normalised, so two responses share a stable hash only if every byte outside the volatile values is identical. A response has no stable form, and is stored unless it is byte-identical to its base blob (Store on change), when a declared field is missing, occurs more than once or has a value over 256 bytes. A form's list and finder change only under a new form version, and every field on the list must be one the canonical content hash ignores (0018), so landing never treats as unchanged a response that ingest would treat as changed. The finder runs only in `k2e land`, on the response just received; no reader ever runs it (One read path). How it locates the values affects only how often a fetch is recognised as unchanged, never correctness, because the skip below is verified on the full bytes.
- **Store on change.** For each fetch, `k2e land` computes `response_sha256` and the stable form, then takes as its base the latest manifest of the same dataset with the same `kind` and `request`, from the current and previous month's prefixes that `--due` already lists. It skips the put, and writes a seen manifest, in two cases only. Identical: a base exists, `response_sha256` equals the base's `payload_id` (this response is that blob, byte for byte), and the blob, read back, hashes to `response_sha256`; no stable form and no age test are needed. Unchanged: a base exists; its `stable_hash` equals this response's; the base's blob (its `payload_id`) is less than 365 days old by its `Last-Modified` (see Bucket rules); and that blob, with the spans the base manifest records for it (`blob_offset`, `blob_length`) replaced by this response's volatile values, hashes to `response_sha256`. In either case a missing or mismatched blob stores. Otherwise it stores the response with the conditional put, as today. The identical case is checked first so that the rule converges. Without it, a response byte-identical to a base 365 days old or older fails the age test, its put is a no-op on the existing key, the blob's `Last-Modified` never moves, and every later fetch is recorded as stored and raises `PayloadLanded`: daily, for an unchanged RBA or APRA table. With it, such a fetch is seen however old the base is, and the next fetch has a base again; its Object Lock consequence and cost are under Bucket rules. The blob is put before its manifest, and a manifest is written for every fetch. A seen manifest's `payload_id` always names a stored blob, and the base manifest already records where that blob's volatile values are, so a rebuild is one step, never a chain, and `k2e land` never runs a finder on a stored blob. The base is per request, so a run that fetches structure and data still deduplicates each. Only the latest is compared: content that returns to an earlier state is stored again, which keeps one blob per change and needs no index.
- **Manifest.** Every manifest keeps the 0018 fields (`fetch_id`, `run_id`, `dataset_id`, `kind`, `request`, `received_at`, allowlisted `headers`, `completeness`, `scope`, `calendar_entry`, `structure`) and adds `response_sha256` (SHA-256 of this response's exact bytes), `response_bytes` (its length), `stable_hash` (null when there is no stable form), `volatile` and `stored` (true when this fetch put its bytes, false when it was seen; a response that differs from its base but whose exact bytes are already stored under their key, as when content returns to an earlier state, is put as a no-op and counts as stored, once: the next fetch of the same bytes is identical to its base and is seen). `volatile` has one entry per volatile field, in body order (empty when there is no stable form): its `path`; its `value`, the exact bytes of the span (base64 in the JSON manifest); its `offset` and `length` in this response as received; and `blob_offset` and `blob_length`, the span of the same field in the blob that `payload_id` names. When stored, or seen as identical, the blob is this response, so the two spans are equal; when seen unchanged, `blob_offset` and `blob_length` are copied from the base manifest's entry. `payload_id` names the blob that holds the bytes: equal to `response_sha256` when stored, the base's blob when seen. A seen manifest is therefore complete evidence of the fetch: when it happened, what was asked, what the headers said, the response's own hash and length, the ABS's own `meta.id` and `meta.prepared` for it and where they sit in the response, and where the rest of its bytes are.
- **One read path.** `k2e-storage` returns a fetch's exact bytes from two inputs only, its manifest and the blob its `payload_id` names: it replaces each `blob_offset` and `blob_length` span of the blob with that entry's `value`, in body order, and checks the result's length against `response_bytes` and its SHA-256 against `response_sha256`. For a stored fetch the result is the blob itself. Spans that overlap, fall outside the blob or are out of order, and a length or hash mismatch, are errors, and the bytes are never served. A rebuild never depends on the current finder: the read path runs no finder, parser or adapter code and reads no form definition, so changing a form's list or finder, or retiring a form version, cannot change or break the rebuild of any manifest already written. The splice and the manifest fields it reads are part of the landing format; changing either needs a new ADR, and a golden test (Tests first) rebuilds a recorded seen fetch of every form version on every test run. Ingest, rebuild, `k2e correct`, `make test-private` and the restore drill all read through it, so each sees what the publisher returned, byte for byte.
- **Ingest unchanged.** The canonical content hash, its comparison with the latest published run, and the ingest-ledger states stay as 0018 defines them, `unchanged` included. A seen fetch gets a ledger row and is processed like any other, normally ending `unchanged`. Invariants 1 and 5 hold as before, because every reader gets the bytes it would have got from a full copy.
- **Events.** `k2e events sync` derives `PayloadLanded` only from manifests with `stored: true` (amends 0015). A seen fetch adds no event, so the Airflow landing asset moves only when content changes; the seen run is processed by the next `k2e ingest`. A response byte-identical to its base blob is always seen (Store on change), so an unchanged table never moves the asset, however old its blob.
- **Checks.** `--freshness` and the CloudWatch object-count alarm are unchanged, since every fetch still writes a manifest. `--integrity` also rebuilds every seen fetch and checks `response_sha256`. The M1 restore drill also rebuilds one seen fetch. `assert_emits_signals` for `k2e land` covers both outcomes, with stored and seen counts and stored bytes per dataset.
- **Bucket rules unchanged.** Conditional puts, Object Lock (governance mode, 10 years), versioning and `prevent_destroy` stay. The capture OIDC role gains `s3:GetObject` under `landing/` to read the base manifest and blob; it still cannot delete or bypass governance. Object Lock retention runs from each object's creation, so a seen fetch's bytes are protected only as long as its base blob, which is older than the seen manifest. That is why a base with different bytes is used only while it is less than 365 days old: every seen fetch's bytes, except an identical fetch's (below), stay under Object Lock for at least nine of the ten years its manifest does. The cost is at most one extra blob a year per request, and only for a request whose content has not changed for a year. Data requests for every v1 and v1.1 input change more often (releases are daily to quarterly), so no estimate below moves; a structure request whose structure does not change adds one structure message a year. The 365-day limit does not apply to a fetch byte-identical to its base blob, which is seen with no age test (Store on change). Its bytes are the base blob itself, whose retention runs from that blob's creation and can end before the seen manifest's. That cannot be avoided without a write on a locked object: a fresh put of the same bytes is a no-op on the same raw-hash key (0018), with or without this ADR, and extending the base's retention on each use would give the capture role `s3:PutObjectRetention`, a write on locked objects, against the drivers. When that retention ends, the blob is not removed: versioning and `prevent_destroy` stay, the capture role still cannot delete, and only the owner could. The identical case costs nothing: no blob is added, only the manifest every fetch writes anyway. A blob is in use while any manifest names it: removing one under a licence problem removes the evidence of every fetch that names it, which is what removal is for.
- **Scope.** Always on, for every source and archetype, with no contract setting, because the rule loses nothing. With an empty volatile list it skips only byte-identical responses, which raw-hash keys already deduplicate, so it is harmless for RBA and APRA, and it records them as seen, so they raise no event.
- **Tests first** (PLAN M1.1, M1.4, M1.5). Property: any inserted, deleted or changed byte outside the volatile values changes `stable_hash`. Property: for any response and any blob with the same stable hash, the land-time rebuild and the read path both return the response exactly, with every form's finder replaced by one that raises, so the read path is shown to need no finder. Golden: a committed synthetic SDMX-JSON blob, its stored manifest and a seen manifest for every form version ever released, each rebuilt through the read path and checked against its `response_sha256` on every test run; an entry is added with each new form version and never removed. Unit: no stable form when a field is missing, repeated or too long. Unit: the read path refuses overlapping, out-of-range or out-of-order spans and a length or hash mismatch. Integration: two responses differing only in `meta.id` and `meta.prepared` give one blob and two manifests, and both read back exactly. Unit: a missing base, a different stable hash, a base blob 365 days old or older with different bytes, a missing blob and a rebuild mismatch each store. Unit: a response byte-identical to a base blob 365 days old or older is seen, with no put and no `PayloadLanded`, and so is the fetch after it. Unit: a body received with a content coding is landed as received, has no stable form and is stored. From M2.4, property: equal stable hashes imply equal canonical content hashes.

```mermaid
flowchart TB
  FETCH["k2e land: one fetch<br/>response bytes R, the body as landed"]
  FORM["response_sha256 of R<br/>stable form and volatile values of R, if any"]
  BASE{"Latest manifest of the same dataset, kind and request<br/>in the current or previous month?"}
  IDENT{"Identical: response_sha256<br/>equals the base's payload_id?"}
  VERIFY{"Base blob read back,<br/>its SHA-256 equals response_sha256?"}
  HASFORM{"R has a stable form?"}
  SAME{"Same stable_hash?"}
  AGE{"Base blob, its payload_id,<br/>less than 365 days old?"}
  READ["Read the base blob<br/>replace the base manifest's blob spans with R's volatile values"]
  MATCH{"SHA-256 of the result<br/>equals response_sha256?"}
  PUT["Conditional put of R at<br/>landing/{source}/{dataset}/{response_sha256}.{ext}"]
  STORED["Manifest, stored: true<br/>payload_id = response_sha256<br/>volatile values and spans, empty with no stable form"]
  SEEN["Manifest, stored: false<br/>payload_id = the base blob<br/>volatile values, offsets and blob spans"]
  EVENT["PayloadLanded, from k2e events sync"]
  FETCH --> FORM --> BASE
  BASE -->|"no"| PUT
  BASE -->|"yes"| IDENT
  IDENT -->|"yes, no age test"| VERIFY
  VERIFY -->|"yes"| SEEN
  VERIFY -->|"no, or blob missing"| PUT
  IDENT -->|"no"| HASFORM
  HASFORM -->|"no"| PUT
  HASFORM -->|"yes"| SAME
  SAME -->|"no"| PUT
  SAME -->|"yes"| AGE
  AGE -->|"no"| PUT
  AGE -->|"yes"| READ
  READ -->|"blob missing"| PUT
  READ -->|"blob read"| MATCH
  MATCH -->|"no"| PUT
  MATCH -->|"yes"| SEEN
  PUT --> STORED --> EVENT
```

The read path, used by every reader. It needs only the manifest and the blob, never a finder.

```mermaid
flowchart LR
  MAN["Manifest of one fetch<br/>payload_id, volatile, response_bytes, response_sha256"]
  BLOB[("Blob named by payload_id")]
  SPLICE["Replace each blob span<br/>with its recorded value, in body order"]
  CHECK{"Spans valid, and length and SHA-256<br/>equal response_bytes and response_sha256?"}
  OUT["Exact bytes of the fetch"]
  ERR["Error, never served"]
  MAN --> SPLICE
  BLOB --> SPLICE
  SPLICE --> CHECK
  CHECK -->|"yes"| OUT
  CHECK -->|"no"| ERR
```

**Where this differs from lead ruling 1.** The ruling is right about the daily poll and about comparing only with the latest stored response. It is wrong or incomplete in four places.

1. The hash. 0018's canonical content hash is computed per run over parsed bronze rows for the contract's scope, under a parser and contract version, and compared with the latest published run. It cannot exist in M1, which has no parser or Postgres, and it ignores everything outside the contract's scope and parsed fields: a new attribute, a footnote, a series outside the scope. Landing would discard such a change for good, and neither a later contract that reads it (a reconform, 0013) nor a parser fix could recover it. The landing comparison must be byte-level.
2. The record. Without the volatile values in the manifest, the exact bytes of every unchanged response are gone, and its hash, if recorded, can never be checked again. With them and their byte offsets, nothing is lost, the rebuild needs no code beyond a splice, and verifying the rebuild before skipping makes correctness depend on SHA-256 of the full response rather than on the canonicaliser.
3. The base. "The latest stored payload of that dataset" compares a data fetch with the structure fetch before it, which never match; the base must be per request.
4. The consequences: `payload_id` in manifests and silver rows, `PayloadLanded`, `--integrity`, the restore drill and the capture role's read access all change, as above.

**Why each other option lost.** Five-year landing size, every figure an estimate from size.py's expected case (`research/20261204-sizing`), not a measurement. N is releases a year.

| Option | ABS objects a year, per dataset | Labour Force objects a year | Labour Force, five years | All v1 and v1.1, five years | Storage cost a month at year five | Exact bytes of every response kept |
|---|---|---|---|---|---|---|
| (a) As designed, 6-hourly | 2N + 1,460 | 1,484 | 1,838 GB | 2,456 GB | about US$61 | Yes |
| (b) Daily only | 2N + 365 | 389 | 482 GB | 644 GB | about US$16 | Yes |
| (c) Daily, store on change (chosen) | 2N stored | 24 | 29.7 GB | 39.9 GB | about US$1.00 | Yes, rebuilt from manifest and blob (not in lead ruling 1's form) |
| (d) Option (c) plus a monthly copy | 2N + max(0, 12 - N) | 24 | 29.7 GB | 41.4 GB | about US$1.04 | Yes |
| (e) Probe first | N + 52 | 64 | 79.3 GB | 107.6 GB | about US$2.70 | Yes |
| (f) Delta for every fetch | 2N deltas at 20 to 50% of a payload | 24 | 5.9 to 14.9 GB | 10.5 to 21.5 GB | about US$0.26 to 0.54 | Yes, through a decoder |

- Arithmetic. Labour Force payload P = 12,000 series x 400 periods x 40 B x 1.2 = 230.4 MB. Mean over five years P5 = P x (1 + 2.5 x 12 / 400) = 247.7 MB (A-013). Five-year landing = 5 x objects a year x P5: (a) 5 x 1,484 x 247.7 MB = 1,838 GB; (b) 5 x 389 x 247.7 MB = 482 GB; (c) 5 x 24 x 247.7 MB = 29.7 GB; (e) 5 x 64 x 247.7 MB = 79.3 GB. The lead's 420 GB for (b) is 230 MB x 365 x 5, without payload growth or release-day fetches.
- The totals add the other seven ABS datasets the same way (expected payloads 0.4 to 24 MB each, about 70 MB together) and 3.2 GB for RBA and APRA, whose objects size.py already counts as deduplicated when unchanged (A-011) and which no option changes.
- (a) and (b) keep size.py's 2N release-day fetches on top of the poll. (c) assumes 2N distinct contents a year per request: each release plus one further change, such as a correction (C-005). (d) adds copies only where content changes less often than monthly: none for monthly datasets, 8 a year for quarterly ones. (e) is size.py's low-case object count with expected payloads, because every probe positive and every weekly fallback still store a full, unique copy. (f)'s delta size is a guess; it depends on how much each release revises (F-6).
- Cost uses ADR 0017's assumed US$0.025 per GB-month, not a checked price, and excludes requests and transfer. Manifests add a few KB per fetch, a few thousand a year for the ABS datasets at a daily poll, well under 1 GB in five years.
- Labour Force scope. Every Labour Force figure scales with its series count. At 1,000 series (sizing F-2), P = 19.2 MB and the five-year figures are (a) 153 GB, (b) 40 GB, (c) 2.5 GB, (e) 6.6 GB; at a few hundred series, three to four times less again. At the high-case payload (2.3 GB, F-2) every Labour Force figure is about ten times larger. Scoping is not decided here; it waits for measurements (lead ruling 1) and multiplies with this decision rather than replacing it.

Option (a) stores 1,484 Labour Force copies a year to hold about 24 distinct contents, failing the cost driver. Option (b), O35 alone, still stores 365 copies a year of mostly identical content; it is also where option (c) falls back to if responses vary more than declared, so it is (c)'s worst case, not an alternative to it. Option (d)'s monthly copy bounds a wrong "unchanged". In the chosen form every skip is verified against the response's own SHA-256, so there is no wrong "unchanged" left to bound, and the copy would protect nothing; even in lead ruling 1's unverified form it would bound a loss without recovering it. The 365-day limit on a base (Bucket rules) is not option (d): it keeps Object Lock cover, not correctness, and adds no copy where content changes within a year. Option (e) cuts fetch traffic, not storage: every full ABS fetch is still a unique object, so it stores 2.7 times option (c). Its `updatedAfter` check needs the watermark, which lives in the ingest ledger in Postgres (DESIGN.md section 7.6), and M1 has no Postgres; the watermark is a date-only `Last-Modified` with a 24-hour overlap, so the probe stays positive for a day or more after each release; and the real API's behaviour is unverified. It stays in M4.3, where it complements this decision: probe decides whether to fetch, this ADR whether to store. Option (f) keeps every byte, as the chosen form does, but needs a new dependency (CLAUDE.md rule 9; Python 3.12's standard library has no delta codec), makes stored responses readable only through a decoder and a keyframe policy, and saves about 18 to 29 GB over five years against (c). The chosen form is already a delta for unchanged fetches, whose delta is the volatile values; delta-encoding changed responses can be reconsidered if measured release deltas are small and landing cost matters. Requesting a format with no per-response fields, such as SDMX-CSV, would let raw-hash keys deduplicate by themselves, but its byte stability and size are unmeasured and the `sdmx` parse is built on SDMX-JSON; under this decision a byte-stable format simply has an empty list, so that choice stays open.

**To measure.** None of this blocks acceptance, because the rule fails safe: measurement decides the savings, not the safety. Before the hourly capture schedule is enabled in M1 (after the owner confirms ABS terms, OT1):

1. For every ABS request on the capture list, data and structure, in the format the contract requests: two responses taken minutes apart and one a day later, with no release between, compared byte by byte. Expected: only the values of `meta.id` and `meta.prepared` differ.
2. Whether series order, observation order, whitespace and number formatting are the same between requests.
3. Whether RBA CSV and APRA XLSX files are byte-identical when unchanged (sizing A-011).
4. The real full payload sizes (sizing item 4), to replace the table above.
5. After the first month of capture: stored and seen manifests per dataset against that month's releases, to test the 2N assumption.
6. Whether each publisher honours `Accept-Encoding: identity` (Body as landed); a request whose manifests all carry a `Content-Encoding` header is stored on every fetch until it does.

If more than the documented fields vary, the decision changes as follows. Extra scalar fields in the envelope (another id, a timestamp, a link with a token) join the list under a new form version, after checking that the canonical content hash ignores them too; the rule is unchanged. If the variation is structural (order, whitespace or number formatting differs between requests), the byte-level form matches nothing, and landing grows as in option (b), about 640 GB in five years, with no data lost. The choice then is between probe first in M1 (e), a format measured to be byte-stable, Labour Force scope (owner), or delta storage (f) with its own ADR. A canonical form that reorders or re-encodes bytes is not acceptable for landing without a new ADR, because it gives up the exact bytes.

**Amendments to 0017**, on acceptance:

1. Decision, first bullet: `k2e land` writes the payload only when the response changed outside its volatile fields (this ADR), and writes a fetch-log manifest for every fetch.
2. Decision, fourth bullet: the OIDC role may read and write under `landing/` (adding `s3:GetObject`, to read the base manifest and blob), and still holds no delete or governance-bypass permission. ABS datasets are due once a day at 02:00 UTC (O35); the hourly workflow is unchanged.
3. Decision, restore drill: the drill also rebuilds one seen fetch and checks it against its `response_sha256`.
4. The cost paragraph ("Cost: a sample ABS CPI response is about 1 MB ...") is replaced by this ADR's estimates: about 40 GB of landing in five years for every v1 and v1.1 input (expected case), about US$1 a month by year five at the same assumed US$0.025 per GB-month; about 640 GB and US$16 a month if responses vary more than declared. Its statements on requests and runner minutes stand.
5. The consequence "ABS raw bytes never repeat (`meta.prepared` changes on every request), so every ABS fetch stores a new object; storage grows with fetch frequency, not with change" is replaced by: ABS raw bytes never repeat because `meta.id` changes on every request (documented; `meta.prepared` differed in one live test), so ABS responses are stored on change, and storage grows with content changes; fetch frequency costs manifests and transfer only.

**Amendments to 0018**, on acceptance:

1. Landing key: unchanged, and still storage identity only. A blob is written only by a fetch whose response changed (this ADR), and a manifest's `payload_id` names the blob that holds its bytes: its own when stored, its base's when seen.
2. Fetch log: adds `response_sha256`, `response_bytes`, `stable_hash`, `volatile` (per field: path, value, offset and length in the response, and the span in the blob) and `stored`.
3. New rule: a fetch's bytes are the blob its `payload_id` names with the manifest's recorded blob spans replaced by its recorded values, checked against `response_bytes` and `response_sha256`. The read path uses only the manifest and the blob, never a finder, parser or adapter, and every reader uses it.
4. Canonical content hash: unchanged, with one constraint added: every volatile field of a landing stable form is a field the canonical content hash ignores.
5. Ingest ledger and its states: unchanged. A seen fetch gets a ledger row and is processed like any other fetch.
6. The landing key, `response_sha256`, `response_bytes` and every recorded offset are over the body as landed: transfer-decoded, with identity encoding requested and no content coding removed (Body as landed).

**Amendment to 0015**, on acceptance: `k2e events sync` derives `PayloadLanded` only from new manifests with `stored: true`.

**Not amended: 0013 and 0009.** 0013's row shape keeps both `payload_id` and `fetch_id` on every silver row, and 0009 serves `/v1/lineage` from `payload_id` and the fetch log. Under this ADR a seen fetch's rows carry its base blob's `payload_id`, whose bytes differ from that fetch's in the volatile values, so `payload_id` on a row names the blob that holds the fetch's bytes (DESIGN edit 5 below), not a hash of them. Neither ADR relies on more than that: the lineage graph still runs from rows to fetches to blobs, and a row's exact source bytes are read through its `fetch_id` and the read path, which every reader already uses.

On acceptance the status lines become: 0015 `Amended by 0035`; 0017 `Amended by 0027 and 0035`; 0018 `Amended by 0035`, each with a LOG.md row.

**DESIGN.md edits, if accepted.**

1. Section 5.3, dataset contract example: `fallback_poll: "0 */6 * * *"` becomes `fallback_poll: "0 2 * * *"`, commented "daily, after the 11:30 release (ADR 0035)".
2. Section 6.1, layers table: the Landing row's content becomes "Exact response bytes of each fetch whose response changed (section 7.3); the key is storage identity only"; the Fetch log row's becomes "One manifest per HTTP fetch, stored or seen (section 7.3)".
3. Section 6.1, entity diagram: `fetch_log` gains `string response_sha256`, `string stable_hash` and `boolean stored`; the `landing_payload` to `fetch_log` relation stays on `payload_id`.
4. Section 6.2, identifiers: Payload id becomes "Lowercase hex SHA-256 of a stored blob's raw bytes"; new rows Response hash (`response_sha256`, lowercase hex SHA-256 of one response's exact bytes) and Stable hash (`{form}:{hex}`, section 7.3).
5. Section 6.3, observation row: the `payload_id` note becomes "Landing blob holding the fetch's bytes; the exact bytes are read through `fetch_id` and the landing read path (section 7.3). Null in gold".
6. Section 6.5: no change.
7. Section 7.1, after the archetype table: each archetype names the landing form of each response format it requests (section 7.3); the forms, their volatile fields and finders are pure code in `k2e-core`: SDMX-JSON messages in `sdmx`, `meta.id` and `meta.prepared`; none for `rba_table` and `apra_xlsx`.
8. Section 7.2, ABS Data API: "`meta.prepared` is the request time and changes on every request, so raw bytes never repeat; this is why vintages are detected by canonical content hash, not payload hash" becomes "`meta.id` changes on every request (documented) and `meta.prepared` differed in one live test, so raw bytes never repeat. Landing stores a response only when it changes outside those fields (section 7.3), and vintages are detected by canonical content hash, not payload hash".
9. Section 7.3: in the fetch-log table, `payload_id` becomes "SHA-256 of the blob holding this response's bytes, at `landing/{source}/{dataset}/{payload_id}.{ext}`; equal to `response_sha256` when `stored`", and rows are added for `response_sha256`, `response_bytes`, `stable_hash`, `volatile` (per field: path, value, offset and length in the response, and the span in the blob) and `stored`. A paragraph "Store on change" is added with the body as landed (identity encoding requested; a content-coded body landed as received), the stable form, the rule (the identical case first, then the 365-day limit on a base with different bytes), the read path, the statement that a rebuild never depends on the current finder, and this ADR's two flowcharts. Step 1, Land, becomes "fetch, put each changed response with a conditional write (an existing key is a no-op), and write a manifest for every fetch". Step 3, Parse, reads each payload through the landing read path. The sequence diagram line `K->>L: conditional put payloads, write manifests` becomes `K->>L: conditional put changed payloads, write every manifest`.
10. Section 7.4: in the Events sentence and table, `PayloadLanded` comes from "fetch-log manifests with `stored: true`". In Capture job, the role "can read and write under `landing/` and cannot delete", and a sentence is added: "`k2e land` stores a response only when it changed (section 7.3)".
11. Section 8.4: `k2e rebuild` reads landing through the read path of section 7.3.
12. Section 11.5: no change; a seen fetch's bytes are its manifest plus its base blob, both covered by the landing row.
13. Section 13, command table: `k2e landing verify --integrity` also "rebuilds every seen fetch and checks `response_sha256`".
14. Section 14, From M1: the capture OIDC role has "read and write under `landing/` only, no delete"; "approved spend of cents per month" becomes "about US$1 a month by year five (ADR 0035, estimate)".
15. Section 17, risks table: new row "Undeclared per-request field in a publisher response | Landing stores every fetch again: cost, not data | Byte diff before capture starts; stored and seen counts per dataset; list fixed under a new form version (ADR 0035)".
16. Appendix A: Fetch log "... and which blob holds its bytes, and whether this fetch stored it"; new entry "Stable hash: SHA-256 over a response's bytes outside its declared volatile fields; equal stable hashes mean the bytes are identical apart from those fields".

**PLAN.md edits, if accepted.**

1. M1.1: `FetchManifest` gains `response_sha256`, `response_bytes`, `stable_hash`, `volatile` (per field: path, value, offset and length, blob offset and length) and `stored`, and `k2e-core` gains the pure landing forms per response format, each a volatile list and a finder (SDMX-JSON `meta.id`, `meta.prepared`). Test first: property `test_stable_hash_changes_outside_volatile`, property `test_rebuild_round_trips_without_finder` (land-time rebuild and read path return the response exactly with every finder replaced by one that raises), unit `test_no_stable_form_when_field_missing_repeated_or_long`.
2. M1.4: the landing store gains the read path (a splice of the manifest's recorded values into the blob's recorded spans, checked against `response_bytes` and `response_sha256`; no finder). Test first: integration on MinIO, `test_volatile_only_difference_one_blob` (one blob, two manifests, the second `stored: false`, both read back exactly); golden `test_rebuild_golden_seen_fetches` (a committed synthetic blob and a seen manifest for every form version, kept for ever, rebuilt on every run); unit `test_read_path_refuses_bad_spans` (overlapping, out-of-range or out-of-order spans, a length or hash mismatch).
3. M1.5: `k2e land` stores on change (DESIGN.md section 7.3), and `--integrity` also rebuilds seen fetches. Test first: unit `test_land_stores_on_any_doubt` (no base in the listed months, a different stable hash, a base blob 365 days old or older with different bytes, a missing base blob, a rebuild mismatch: each stores); unit `test_identical_to_old_base_is_seen` (a response byte-identical to a base blob 365 days old or older is seen with no put and no event, and so is the next fetch); unit `test_content_coded_body_is_stored` (landed as received, no stable form); unit `test_base_is_per_request` (alternating structure and data fetches both deduplicate); `assert_emits_signals` for both outcomes.
4. M1.6: ABS dataset contracts set `fallback_poll: "0 2 * * *"` (O35).
5. M1.7: the capture OIDC role may put, get and list under `landing/` (was put and list); `test_landing_plan_policy` also fails on any delete or governance-bypass action for that role.
6. M1.8: before the hourly schedule is enabled, two dispatched runs a few minutes apart and one a day later are compared byte by byte for every ABS request and recorded in a research record; the volatile list is changed under a new form version if more varies.
7. M1.9: the restore drill also rebuilds one seen fetch; the cost-model check compares the bucket with this ADR's estimates.
8. M1 done-criteria: the `test_land.py` criterion adds "a response differing only in its volatile fields adds a manifest with `stored: false` and no blob, and reads back exactly"; a new criterion reads "the byte-diff record exists, and after 7 days of capture every ABS manifest between releases has `stored: false`".
9. M1 risks: "More fields vary than declared: no data is lost; landing grows as under option (b) of ADR 0035 until the list is fixed".
10. M2.4: the golden test compares two ABS fetches differing in `meta.id` and `meta.prepared`; add property `test_equal_stable_hash_equal_canonical_hash`.
11. M2.3, M2.8, M2.9, M3.9 and M4.9 read landing through the read path; M2.9's rebuild property generates histories that include seen fetches.
12. M3.5: `PayloadLanded` comes only from manifests with `stored: true`; test that a seen manifest yields no event.
13. Section 6, decision log: row O35's "Recorded in" becomes "ADR 0035; this plan (M1.6)".
14. Appendix A: `k2e landing verify` purpose becomes "Capture freshness, blob integrity and rebuild of seen fetches".

## Consequences

Good:
- Landing grows with content changes: about 40 GB in five years for every v1 and v1.1 input (expected case, estimate), about US$1 a month by year five, against about 2.5 TB under the current design.
- No response is lost or altered: every fetch's exact bytes are recoverable and checked against its own SHA-256, so rebuild, correction, reconform and the as-served audit work as they did with full copies, and the ABS's own response id is kept for every fetch.
- Correctness rests on SHA-256 of the full response, not on the canonicaliser: a fault in finding volatile values can only cost storage.
- The read path is a splice over offsets the manifest records, with no finder, parser or adapter, so changing or retiring a form can never lose the bytes of an earlier fetch, and `k2e-storage` depends on no adapter.
- Fetch frequency no longer drives storage, so the calendar-driven fetches of M4 and any later change of poll cost manifests, not copies.
- The fetch log now says directly which fetches returned the same bytes, which capture audits and the `calendar` vintage guard (DESIGN.md section 6.3) can read without parsing.

Bad:
- A seen fetch's bytes depend on two objects, its manifest and its base blob, instead of one, and losing a base loses every fetch that names it. The base is older than the seen manifest, so its Object Lock retention ends first; the 365-day limit on a base keeps at least nine of the manifest's ten years covered, at the cost of up to one extra blob a year for a request whose content does not change. A response byte-identical to its base blob keeps that blob's retention instead, which can end first, because nothing can renew it without a write on a locked object.
- The splice and the manifest fields it reads become part of the landing format, changed only by a new ADR, and a golden seen manifest for every form version is kept for ever.
- Each seen fetch reads its base blob: about 300 MB a day for all ABS datasets at expected sizes, transferred from S3 to a GitHub-hosted runner, plus memory for two payloads (2.3 GB each in Labour Force's high case). Transfer is not priced here; the M1.9 cost check covers it. If the M10 cost model moves landing to Infrequent Access after 90 days, reads of old bases are charged per GB.
- The capture role gains read access under `landing/`; the manifest gains five fields, `volatile` carrying six values per volatile field; and a manifest's `payload_id` no longer always equals the hash of that fetch's response (`response_sha256` does).
- `--integrity` hashes every seen fetch in full, about one Labour Force payload per day of capture (estimate), so a full check over years takes minutes and may need a time window.
- Fetch traffic is unchanged: Labour Force is still downloaded in full once a day (about 230 MB, estimate) until probe arrives in M4.
- Until measured, the ABS list rests on documentation for `meta.id` and one live test for `meta.prepared`. If more varies, the savings vanish, not the data, until the list is fixed.
- More to build in M1: the stable form, the read path and their tests.
- Found while checking events, not decided here: DESIGN.md section 7.4 has the `poll__{dataset_id}` DAG, when triggered by the landing asset, run `k2e ingest`, which fetches and lands again. With `PayloadLanded` on every manifest that loops without end; with this ADR it stops after one seen fetch. That trigger should run `k2e ingest --no-fetch`; raised for M5.
