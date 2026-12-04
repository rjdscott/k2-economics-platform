# k2e-contracts

Pydantic v2 models for the contract kinds of DESIGN.md section 5 (ADR 0006). M0.4a covers `Source`, `Dataset` and `Calendar`; M0.4b adds `Product`, `Codelist` and the committed JSON Schema, M0.5 the YAML loader and `k2e contracts lint`.

`models.validate_contract(data)` validates loaded contract data as the model its `kind` names (`models.KINDS`). The models are pure: no IO, no YAML loading, no time zone database.

Rules the models enforce:

- Unknown fields are errors, enumerations are closed, identifiers match their DESIGN 6.2 shapes, and every error names its field path.
- Exact decimals (quality thresholds) are written as quoted strings, such as `max_pct: "12.5"`. A float is rejected, because an unquoted YAML decimal may lose digits before validation (ADR 0028). Integers are accepted.
- Booleans and integers are strict: `"true"` is not `true` and `"20"` is not `20`.
- Rules inside one contract: a dataset id starts with its source, its calendar is its source's, aliases and mapped keys have one code per dimension, featured series are declared aliases, and calendar entries name datasets of the calendar's source.

Rules that need other contracts or the zone database (references, the licence gate, `RBA-Financial-Data`, access terms, politeness against the hourly limit, real IANA zones) are lint's (M0.5).

```mermaid
classDiagram
  direction LR
  class Header {
    apiVersion k2e/v1
    kind
    id
    version semver
  }
  class Source {
    id abs
    archetype
    base_url
    attribution
  }
  class Licence {
    id
    url
    confirmed
    confirmed_on
    evidence
    redistribution
  }
  class AccessTerms {
    automated_access
    max_requests_per_hour
    evidence
    confirmed_on
  }
  class Politeness {
    max_requests_per_minute
    timeout
    max_retries
  }
  class Dataset {
    id source.name
    source
    third_party_content
    archetype
    ingest
    structure
    series_aliases
    quality
    sla
    serving
    key_mapping
  }
  class Calendar {
    id equals the source id
  }
  class CalendarEntry {
    dataset_id
    scheduled_at local time
    timezone IANA name
    note
  }
  Header <|-- Source
  Header <|-- Dataset
  Header <|-- Calendar
  Source *-- Licence : licence
  Source *-- AccessTerms : access_terms
  Source *-- Politeness : politeness
  Dataset *-- "0..1" Licence : licence_override, narrows only
  Dataset "*" --> "1" Source : source
  Calendar "0..1" --> "1" Source : id
  Calendar *-- "*" CalendarEntry : entries
  CalendarEntry "*" --> "1" Dataset : dataset_id
  Dataset ..> Calendar : ingest.schedule.calendar
```
