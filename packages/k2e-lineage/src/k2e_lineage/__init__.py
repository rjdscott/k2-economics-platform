"""OpenLineage emitter writing JSON lines to a file (ADR 0009, DESIGN 11.1).

Every pipeline step emits its OpenLineage run events through `emit`. Events are appended as
JSON lines to one file; Marquez as an optional sink arrives with the `up-obs` profile (M7).
"""

import os
from pathlib import Path

from openlineage.client.event_v2 import RunEvent
from openlineage.client.serde import Serde

LINEAGE_FILE_ENV = "K2E_LINEAGE_FILE"
"""Names the lineage file; `assert_emits_signals` points it at a temporary file."""

DEFAULT_LINEAGE_FILE = "build/openlineage/events.jsonl"
"""Relative to the working directory; `build/` is git-ignored."""


def emit(event: RunEvent) -> None:
    """Append `event` as one JSON line to the file named by `K2E_LINEAGE_FILE`, else the default.

    Invariant: the line is the event's own JSON (the library's `Serde`, the format of its file
    transport), whatever the environment. `OpenLineageClient` is not used, because it reads
    `openlineage.yml` (from `OPENLINEAGE_CONFIG`, the working directory or the home directory)
    and `OPENLINEAGE_*` variables, which can filter, disable, redirect or add facets to events
    without a trace (rule 10). There is no off switch.

    Side effects: creates the file and its parent directories. The variable is read on every
    call. The event's `runId` is the step's `run_id`, so it must be a UUID (`Run` validates it).
    """
    path = Path(os.environ.get(LINEAGE_FILE_ENV, DEFAULT_LINEAGE_FILE))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as lines:
        lines.write(Serde.to_json(event) + "\n")
