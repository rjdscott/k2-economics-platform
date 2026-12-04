"""M0.7: `k2e_lineage.emit` appends OpenLineage events to a JSON-lines file (file transport)."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from k2e_lineage import DEFAULT_LINEAGE_FILE, LINEAGE_FILE_ENV, emit
from openlineage.client.event_v2 import Job, Run, RunEvent, RunState
from openlineage.client.serde import Serde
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


# Each kind of ambient OpenLineage configuration the client would read (R-005). A filter
# matching the job drops the event; the others disable emission or add facets to it.
DROP_SAMPLE_STEP = "filters:\n  - type: exact\n    match: sample_step\n"
AMBIENT: dict[str, tuple[dict[str, str], str | None]] = {
    # case: (environment variables, where openlineage.yml goes: cwd, home or config)
    "openlineage.yml in the working directory": ({}, "cwd"),
    "openlineage.yml in the home directory": ({}, "home"),
    "OPENLINEAGE_CONFIG": ({}, "config"),
    "OPENLINEAGE__ filter": (
        {"OPENLINEAGE__FILTERS": '[{"type": "regex", "regex": "sample"}]'},
        None,
    ),
    "OPENLINEAGE__ facets": (
        {
            "OPENLINEAGE__FACETS__ENVIRONMENT_VARIABLES": '["K2E_TEST_SECRET"]',
            "OPENLINEAGE__TAGS__JOB__TEAM": "data",
            "K2E_TEST_SECRET": "not-for-lineage",
        },
        None,
    ),
    "OPENLINEAGE_DISABLED": ({"OPENLINEAGE_DISABLED": "true"}, None),
    "OPENLINEAGE_URL": ({"OPENLINEAGE_URL": "http://127.0.0.1:9"}, None),
}


@pytest.mark.parametrize(("env", "config_at"), AMBIENT.values(), ids=AMBIENT.keys())
def test_emit_ignores_ambient_openlineage_configuration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, env: dict[str, str], config_at: str | None
) -> None:
    """Rule 10: lineage is emitted by default. No stray file or variable can drop, disable,
    redirect or alter an event; the line written is exactly the event's own JSON."""
    work, home = tmp_path / "work", tmp_path / "home"
    work.mkdir()
    (home / ".openlineage").mkdir(parents=True)
    monkeypatch.chdir(work)
    monkeypatch.setenv("HOME", str(home))
    if config_at is not None:
        config = {
            "cwd": work / "openlineage.yml",
            "home": home / ".openlineage" / "openlineage.yml",
            "config": tmp_path / "elsewhere.yml",
        }[config_at]
        config.write_text(DROP_SAMPLE_STEP)
        if config_at == "config":
            monkeypatch.setenv("OPENLINEAGE_CONFIG", str(config))
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    path = tmp_path / "events.jsonl"
    monkeypatch.setenv(LINEAGE_FILE_ENV, str(path))
    run_id = str(generate_new_uuid())
    at = datetime(2026, 12, 4, tzinfo=UTC).isoformat()

    emit(fixed_event(run_id, at))

    assert path.read_text() == Serde.to_json(fixed_event(run_id, at)) + "\n"


def fixed_event(run_id: str, at: str) -> RunEvent:
    return RunEvent(
        eventType=RunState.COMPLETE,
        eventTime=at,
        run=Run(runId=run_id),
        job=Job(namespace="k2e", name="sample_step"),
    )
