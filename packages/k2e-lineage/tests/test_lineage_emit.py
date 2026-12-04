"""M0.7: `k2e_lineage.emit` appends OpenLineage events to a JSON-lines file (file transport)."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from k2e_lineage import DEFAULT_LINEAGE_FILE, LINEAGE_FILE_ENV, emit
from openlineage.client.event_v2 import Job, Run, RunEvent, RunState
from openlineage.client.uuid import generate_new_uuid


def event(run_id: str, state: RunState) -> RunEvent:
    return RunEvent(
        eventType=state,
        eventTime=datetime.now(UTC).isoformat(),
        run=Run(runId=run_id),
        job=Job(namespace="k2e", name="sample_step"),
    )


def test_emit_appends_one_json_line_per_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "nested" / "events.jsonl"
    monkeypatch.setenv(LINEAGE_FILE_ENV, str(path))
    run_id = str(generate_new_uuid())

    emit(event(run_id, RunState.START))
    emit(event(run_id, RunState.COMPLETE))

    lines = [json.loads(line) for line in path.read_text().splitlines()]
    assert [(e["eventType"], e["run"]["runId"]) for e in lines] == [
        ("START", run_id),
        ("COMPLETE", run_id),
    ]


def test_emit_defaults_to_the_build_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(LINEAGE_FILE_ENV, raising=False)
    monkeypatch.chdir(tmp_path)

    emit(event(str(generate_new_uuid()), RunState.COMPLETE))

    assert DEFAULT_LINEAGE_FILE == "build/openlineage/events.jsonl"
    assert len((tmp_path / DEFAULT_LINEAGE_FILE).read_text().splitlines()) == 1
