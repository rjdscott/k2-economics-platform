"""OpenLineage emitter over the file transport (ADR 0009, DESIGN 11.1).

Every pipeline step emits its OpenLineage run events through `emit`. Events are appended as
JSON lines to one file; Marquez as an optional sink arrives with the `up-obs` profile (M7).
"""

import os
from pathlib import Path

from openlineage.client import OpenLineageClient
from openlineage.client.event_v2 import RunEvent
from openlineage.client.transport.file import FileConfig, FileTransport

LINEAGE_FILE_ENV = "K2E_LINEAGE_FILE"
"""Names the lineage file; `assert_emits_signals` points it at a temporary file."""

DEFAULT_LINEAGE_FILE = "build/openlineage/events.jsonl"
"""Relative to the working directory; `build/` is git-ignored."""


def emit(event: RunEvent) -> None:
    """Append `event` as one JSON line to the file named by `K2E_LINEAGE_FILE`, else the default.

    Side effects: creates the file and its parent directories. The variable is read on every
    call. OpenLineage's own `OPENLINEAGE_DISABLED=true` turns emission off. The event's `runId`
    is the step's `run_id`, so it must be a UUID (the client validates it).
    """
    path = Path(os.environ.get(LINEAGE_FILE_ENV, DEFAULT_LINEAGE_FILE))
    path.parent.mkdir(parents=True, exist_ok=True)
    # ponytail: a client per event, so the path is re-read each call; cache one if a step ever
    # emits enough events for construction to matter.
    transport = FileTransport(FileConfig(log_file_path=str(path), append=True))
    OpenLineageClient(transport=transport).emit(event)
